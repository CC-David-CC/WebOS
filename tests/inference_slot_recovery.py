"""Use an isolated, funded PostgreSQL fixture with two synthetic account keys."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
import secrets
from uuid import uuid4

from webos_inference.metering import Metering, sign
from webos_inference.store import ACCOUNT_CONCURRENCY, InferenceError, Store


def check_slots(store, meter, group, slot, keys):
    first, second = keys
    messages = [{"role": "user", "content": "fixture"}]
    result = {"model": group, "choices": [{"message": {"role": "assistant", "content": "ok"},
                                           "finish_reason": "stop"}],
              "usage": {"prompt_tokens": 3, "completion_tokens": 1}}

    def admit(key=first, retry=None):
        retry = retry or str(uuid4())
        return store.admit(key, group, messages, 7, retry, sha256(retry.encode()).digest(),
                           meter_order=(meter.tariff, [group], 8))

    def worker(row, op, **changes):
        event = dict(slot=slot, request=str(row["id"]), execution=str(row["id"]))
        if op == "authorize":
            event.update(inputs=8, outputs=8)
        else:
            event.update(counters=dict(resident=0, host_ram=0, local_disk=0, evaluated=3, accepted=1, unknown=0),
                         single_leg=True, native_instance="fixture", native_request="mock", outcome="stop")
        event.update(changes)
        return meter.event(store, op, event, sign(meter.slots[slot][1], op, event))

    def attempt(key):
        try:
            return admit(key)
        except InferenceError as error:
            assert (error.status, error.code) == (429, "account_busy")
            return None

    def inspect(row):
        with store.transaction() as db:
            state = db.execute("""
                SELECT status,terminal,cc,settled_at IS NOT NULL AS settled FROM request r
                JOIN meter_order m ON m.request_id=r.id WHERE r.id=%s
            """, (row["id"],)).fetchone()
            entries = db.execute("""
                SELECT status, amount FROM webos_ledger.operations
                WHERE reference IN ('inference-hold:'||%s,'gpu:'||%s) ORDER BY seq
            """, (str(row["id"]), str(row["id"]))).fetchall()
            return state, entries

    retry = str(uuid4())
    batch = [admit(retry=retry)] + [admit() for _ in range(ACCOUNT_CONCURRENCY - 1)]
    assert attempt(first) is None
    other = admit(second)
    store.finish(other, "cancelled")
    for row in batch:
        assert worker(row, "authorize")["granted"]
        store.save_reply(row, result, 2, (3, 1))
        assert worker(row, "receipt", single_leg=False, final_counts=False)["review"] == "unclassified"
    assert attempt(first) is None
    for row in batch:
        store.finish(row, "completed")
        status, ledger = inspect(row)
        assert status["terminal"] == "completed" and not status["settled"]
        assert status["status"] == "generated" and [entry["status"] for entry in ledger] == ["held"]
    replay = admit(retry=retry)
    assert replay["id"] == batch[0]["id"] and replay["replay"]
    before = list(map(inspect, batch))
    with ThreadPoolExecutor(max_workers=8) as pool:
        accepted = [r for r in pool.map(attempt, [first] * 8) if r]
    assert len(accepted) == ACCOUNT_CONCURRENCY, len(accepted)
    assert before == list(map(inspect, batch))
    for row in accepted:
        store.finish(row, "cancelled")
    for row in batch:
        for _ in range(2):
            assert worker(row, "receipt") == {"acknowledged": True}
        status, ledger = inspect(row)
        assert status["settled"] and status["status"] == "completed"
        assert [entry["status"] for entry in ledger] == ["released", "posted"]
        assert ledger[1]["amount"] == status["cc"] > 0

    stale, granted, recent = admit(), admit(), admit()
    with store.transaction() as db:
        db.execute("UPDATE request SET started_at=now()-interval '181 minutes' WHERE id=ANY(%s)",
                   ([stale["id"], granted["id"]],))
        db.execute("UPDATE request SET started_at=now()-interval '179 minutes' WHERE id=%s", (recent["id"],))
    with store.transaction() as dispatch:
        meter.lock(dispatch, granted["id"])
        assert store.recover() == 1
        assert inspect(granted)[0]["status"] == "running"
    assert worker(granted, "authorize")["granted"]
    before = list(map(inspect, [granted, recent]))
    assert store.recover() == 0
    assert list(map(inspect, [granted, recent])) == before
    status, ledger = inspect(stale)
    assert status["status"] == "interrupted" and status["settled"] and not ledger
    try:
        worker(stale, "authorize")
    except InferenceError as error:
        assert error.status == 409
    else:
        raise AssertionError("late grant after retirement")
    store.finish(recent, "cancelled")
    store.save_reply(granted, result, 2, (3, 1))
    worker(granted, "receipt")
    store.finish(granted, "completed")
    assert inspect(granted)[0]["settled"]


if __name__ == "__main__":
    store = Store(os.environ["TEST_INFERENCE_SERVICE"])
    with store.transaction() as db:
        fixture = db.execute("SELECT current_database() AS name, inet_server_addr() IS NULL AS local").fetchone()
        if not __debug__ or not fixture["local"] or not fixture["name"].startswith("webos_qa_"):
            raise RuntimeError("Use a disposable local WebOS QA database with assertions enabled.")
        keys = db.execute("""
            SELECT DISTINCT ON (owner) id, owner, label FROM api_key
            WHERE revoked_at IS NULL ORDER BY owner, id LIMIT 2
        """).fetchall()
    group = "qwen4-llm-49-gpu"
    slot = "fixture-slot"
    meter = Metering(store.active_tariff(), secrets.token_bytes(32), {slot: (group, secrets.token_bytes(32))})
    check_slots(store, meter, group, slot, keys)
    print("Passed concurrent admission, held receipts, late settlement and stale pre-grant recovery.")
