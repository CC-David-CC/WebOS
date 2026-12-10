"""Check failed and interrupted goal receipts in a disposable, metered PostgreSQL fixture."""
import json
import os
import secrets
from uuid import uuid4

from webos_inference.metering import Metering, goal_usage, sign
from webos_inference.store import Store


def check_waived_goal(store, meter, group, slot, owner, terminal):
    job, attempt, goal = uuid4(), uuid4(), uuid4()
    key = meter.slots[slot][1]
    with store.transaction() as db:
        db.execute("INSERT INTO request(id,owner,model,status,input_messages,input_chars) "
                   "VALUES(%s,%s,%s,'running',1,1)", (job, owner, group))
        meter.order(db, job, meter.tariff, [group], 8, goal=goal)

    identity = dict(request=str(job), execution=str(attempt), slot=slot)
    auth = dict(identity, inputs=24, outputs=8)
    assert meter.event(store, "authorize", auth, sign(key, "authorize", auth))["granted"]
    with store.transaction() as db:
        meter.finish(db, job, terminal)
    pending = goal_usage(store, owner, goal)
    assert pending["requests"] == pending["pending"] == 1 and pending["cc"] == pending["evaluated"] == 0, pending

    counts = dict(resident=6, host_ram=5, local_disk=4, evaluated=9, accepted=2)
    receipt = dict(identity, outcome=terminal, single_leg=True, native_instance=str(uuid4()),
                   native_request=str(uuid4()), counters=dict(counts, unknown=0))
    for _ in range(2):
        assert meter.event(store, "receipt", receipt, sign(key, "receipt", receipt)) == {"acknowledged": True}

    with store.transaction() as db:
        money = db.execute("SELECT count(*) FILTER (WHERE status='posted') AS posts, "
                           "count(*) FILTER (WHERE status='held') AS holds FROM webos_ledger.operations "
                           "WHERE reference IN (%s,%s)", ('gpu:' + str(job), 'inference-hold:' + str(job))).fetchone()
    measured = goal_usage(store, owner, goal)
    assert money == dict(posts=0, holds=0), money
    assert measured == dict(goal=str(goal), requests=1, pending=0, cc=0, **counts), measured
    print(json.dumps(dict(case="verified work on a waived " + terminal + " request", **measured, **money)), flush=True)
    return measured


if __name__ == "__main__":
    from inference_receipt_recovery import check_checkpoint_recovery

    store = Store(os.environ["TEST_INFERENCE_SERVICE"])
    owner = os.environ["TEST_INFERENCE_ACCOUNTS"].split(",")[0]
    group = "qwen4-llm-49-gpu"
    slot = "fixture-slot"
    meter = Metering(store.active_tariff(), secrets.token_bytes(32), {slot: (group, secrets.token_bytes(32))})
    for terminal in ("failed", "interrupted"):
        check_waived_goal(store, meter, group, slot, owner, terminal)
    for result in check_checkpoint_recovery(store, meter, group, slot, owner):
        print(json.dumps(result), flush=True)
