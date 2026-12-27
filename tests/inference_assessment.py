"""Run in an isolated PostgreSQL fixture with a funded actor and active tariff."""
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import psycopg

from webos_inference.metering import Metering, sign, goal_usage, turn_usage
from webos_inference.store import Store

store = Store(os.environ["TEST_INFERENCE_SERVICE"])
owner = os.environ["TEST_INFERENCE_ACCOUNTS"].split(",")[0]
group = "qwen4-r730-gpu"
slot = "fixture"
key = secrets.token_bytes(32)
meter = Metering(store.active_tariff(), secrets.token_bytes(32), {slot: (group, key)})
reason = "Authorized synthetic regression"
policy = "highest_input_v1"


def sql(query, *args):
    with store.connect() as db:
        return db.execute(query, args).fetchone()


def fixture(output=65, **overrides):
    job, goal, thread, turn = (uuid4() for _ in range(4))
    with store.connect() as db:
        db.execute("INSERT INTO request(id,owner,model,status,input_messages,input_chars) "
                   "VALUES(%s,%s,%s,'running',1,1)", (job, owner, group))
        meter.order(db, job, meter.tariff, [group], 400000, thread, turn, goal)
    identity = dict(request=str(job), execution=str(uuid4()), slot=slot)
    auth = dict(identity, inputs=13488, outputs=400000)
    assert meter.event(store, "authorize", auth, sign(key, "authorize", auth))["granted"]
    with store.connect() as db:
        db.execute("UPDATE request SET status='generated',input_tokens=13488,output_tokens=%s WHERE id=%s",
                   (output, job))
        meter.finish(db, job, "completed")
    body = dict(identity, native_instance=str(uuid4()), native_request=str(uuid4()),
                outcome="stop", single_leg=True,
                counters=dict(resident=0, host_ram=0, local_disk=0, evaluated=4147, unknown=9341, accepted=output))
    body.update(overrides)
    assert meter.event(store, "receipt", body, sign(key, "receipt", body))["review"] == "unclassified"
    return job, goal, thread, turn, body


def preview(job, method=policy):
    return sql("SELECT preview_assessment(%s,%s,%s) AS q", job, method, reason)["q"]


def apply(job, q, op):
    return sql("SELECT apply_assessment(%s,%s,%s,%s,%s) AS price",
               job, q["policy"], reason, q["digest"], op)["price"]


def refuse(fn):
    try:
        fn()
    except psycopg.Error as exc:
        assert exc.sqlstate in ("P0001", "P0002", "42501"), exc
        return
    raise AssertionError("Invalid decision succeeded")


def money(job):
    return sql("""SELECT r.cc, r.status, h.status AS hold, p.amount, p.description, m.receipt_hash IS NULL AS separate,
                    o.settled_at IS NOT NULL AS settled, d.receipt_hash AS diagnostic
                  FROM request r JOIN meter_order o ON o.request_id=r.id JOIN meter m USING(request_id)
                  JOIN meter_diagnostic d USING(request_id)
                  JOIN webos_ledger.operations h ON h.reference='inference-hold:'||r.id
                  LEFT JOIN webos_ledger.operations p ON p.reference='gpu:'||r.id WHERE r.id=%s""", job)


def late(body):
    corrected = dict(body, counters=dict(body["counters"], unknown=0, host_ram=9341))
    return meter.event(store, "receipt", corrected, sign(key, "receipt", corrected))


for output, expected, method in [(65, 7659, policy), (37, 7556, policy), (37, 0, "waive_v1")]:
    job, goal, thread, turn, body = fixture(output)
    before = money(job)
    q = preview(job, method)
    assert q["cc"] == expected and q["returned"] == q["reserved"] - expected
    refuse(lambda: apply(job, dict(q, digest="bad"), uuid4()))
    assert money(job) == before and before["hold"] == "held"
    op = uuid4()
    if expected:
        with store.connect() as db:
            db.execute("""CREATE FUNCTION inject_failure() RETURNS trigger LANGUAGE plpgsql AS $$
                          BEGIN RAISE EXCEPTION 'Injected after hold release'; END $$""")
            db.execute("CREATE TRIGGER inject BEFORE INSERT ON webos_ledger.operations "
                       "FOR EACH ROW EXECUTE FUNCTION inject_failure()")
        refuse(lambda: apply(job, q, op))
        assert money(job) == before
        with store.connect() as db:
            db.execute("DROP TRIGGER inject ON webos_ledger.operations")
            db.execute("DROP FUNCTION inject_failure()")
    gate = Barrier(2)

    def retry(_):
        gate.wait()
        return apply(job, q, op)

    with ThreadPoolExecutor(2) as pool:
        assert list(pool.map(retry, range(2))) == [expected, expected]
    refuse(lambda: apply(job, q, uuid4()))
    after = money(job)
    assert after["status"] == "completed" and after["cc"] == expected and after["hold"] == "released"
    assert after["amount"] == (expected or None) and after["settled"] and after["separate"]
    assert after["diagnostic"] == before["diagnostic"]
    if expected:
        assert "Operator assessment" in after["description"]
    for review in (0, 1):
        for row in (goal_usage(store, owner, goal), turn_usage(store, owner, thread, turn)):
            assert row["unknown"] == 9341 and row["evaluated"] == 4147 and row["host_ram"] == 0
            assert row["cc"] == row["assessed_cc"] == expected and row["waivers"] == int(not expected)
            assert row["pending"] == 0 and row["assessment_reviews"] == review
        if not review:
            assert late(body)["acknowledged"]
    assert money(job) == after
    print("PASS", method, output, expected, "CC including rollback, concurrent retry and late evidence")

job, goal, thread, turn, body = fixture()
q = preview(job)
sql("UPDATE meter_order SET client_ceiling=1 WHERE request_id=%s RETURNING 1", job)
refuse(lambda: apply(job, q, uuid4()))
sql("UPDATE meter_order SET client_ceiling=NULL WHERE request_id=%s RETURNING 1", job)
with store.connect() as db:
    db.execute("SET LOCAL ROLE assessment_denied")
    refuse(lambda: db.execute("SELECT webos_inference.preview_assessment(%s,%s,%s)", (job, policy, reason)))
assert late(body)["acknowledged"]
refuse(lambda: apply(job, q, uuid4()))
assert money(job)["amount"] == 3036
job, *_ = fixture(final_counts=False)
refuse(lambda: preview(job))
job, *_ = fixture()
sql("UPDATE meter_diagnostic SET evidence=jsonb_set(evidence,'{native_request}','\"tampered\"') "
    "WHERE request_id=%s RETURNING 1", job)
refuse(lambda: preview(job))
print("PASS permissions, ceiling, invalid evidence and corrected receipt before operator")

job, goal, thread, turn, body = fixture()
q = preview(job)
gate = Barrier(2)


def assess_racing():
    gate.wait()
    try:
        return apply(job, q, uuid4())
    except psycopg.errors.NoDataFound:
        return None


def deliver_racing():
    gate.wait()
    return late(body)


with ThreadPoolExecutor(2) as pool:
    assessed, corrected = pool.submit(assess_racing), pool.submit(deliver_racing)
    assert corrected.result()["acknowledged"]
    result = assessed.result()
row = money(job)
assert row["settled"] and row["cc"] == row["amount"] == (result or 3036)
assert row["separate"] == (result is not None)
assert row["hold"] == "released"
print("PASS concurrent worker correction versus assessment")

# Prove a named assessor can preview and apply via membership alone.
job, goal, thread, turn, body = fixture()
with store.connect() as db:
    db.execute("CREATE ROLE assessment_named")
    db.execute("GRANT webos_inference_assessor TO assessment_named")
    db.execute("SET SESSION AUTHORIZATION assessment_named")
    q = db.execute("SELECT webos_inference.preview_assessment(%s,%s,%s) AS q",
                   (job, policy, reason)).fetchone()["q"]
    assert q["operator"] == "assessment_named"
    db.execute("SELECT webos_inference.apply_assessment(%s,%s,%s,%s,%s)",
               (job, policy, reason, q["digest"], uuid4()))
assert sql("SELECT operator_name FROM meter_assessment WHERE request_id=%s", job)["operator_name"] == "assessment_named"
with store.connect() as db:
    db.execute("UPDATE request SET owner=NULL WHERE id=%s", (job,))
    assert db.execute("SELECT codex_goal FROM meter_order WHERE request_id=%s", (job,)).fetchone()["codex_goal"] is None
    assert db.execute("SELECT cc FROM meter_assessment WHERE request_id=%s", (job,)).fetchone()["cc"] == 7659
    db.rollback()
print("PASS named operator role, privacy cleanup and retained decision")
