"""Native scheduler test using only the disposable database from check_postgres."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
from time import monotonic, sleep
from threading import Event
from unittest.mock import patch
import uuid

from check_postgres import (BODY, MODEL, RESULT, SECRET, SERVICE, SLOT, Store, InferenceError,
                            database, event, metering, operations, query, setup)
from webos_inference.lane_store import LaneStore, Scope, Reservation

ROOT = Path(__file__).resolve().parents[1]
SECOND = "test-peer"


def digest(value):
    return hashlib.sha256(str(value).encode()).digest()


def denied(status, call, *args, **kwargs):
    try:
        call(*args, **kwargs)
    except InferenceError as error:
        assert error.status == status, (error.status,error.code)
    else:
        raise AssertionError("unexpected success")


def run():
    now = datetime.now(timezone.utc)
    lanes = LaneStore(uuid.uuid4(), clock=lambda: now)
    store = Store(SERVICE, lanes=lanes)
    before = query(store,"SELECT seq FROM webos_ledger.operations WHERE status='held' ORDER BY seq")
    a,b = setup(store)
    meter = metering.Metering(store.active_tariff(), SECRET,
                              {SLOT:(MODEL,SECRET), SECOND:(MODEL,SECRET)})
    with store.connect() as db:
        db.execute((ROOT/"011_lane_queue.sql").read_text())
    with store.connect() as db:
        grants = (ROOT/"lane_grants.psql").read_text()
        # Parse the sample against the same isolated role without adding roles.
        db.execute("\n".join(line for line in grants.splitlines() if not line.startswith("\\"))
                   .replace(':"role"', "CURRENT_USER"))
    with store.transaction() as db:
        lanes.queue.register(db, lanes.epoch)

    def scope(k):
        return Scope(digest(k["owner"]), digest(k["id"]))

    def enqueue(turn, k=a, slots=(SLOT,), **kwargs):
        return lanes.enqueue(store,k,turn,digest(turn),scope(k),digest(turn),digest(turn),slots,**kwargs)

    def admit(t, turn, k=a, ceiling=None):
        order = (meter.tariff,[MODEL],8,uuid.uuid4(),uuid.uuid4(),None,ceiling)
        res = Reservation(t.id, scope(k), digest(turn),digest(turn),45) if t else None
        return store.admit(k,MODEL,BODY["messages"],17,turn,digest(turn),meter_order=order,lane=res)

    def status(t, op="status", who=None):
        with store.transaction() as db:
            return getattr(lanes,op)(db,who or scope(a),t.id).state

    def advance(seconds):
        nonlocal now
        while seconds:
            step = min(15,seconds)
            now += timedelta(seconds=step)
            seconds -= step
            with store.transaction() as db:
                lanes.queue.heartbeat(db, lanes.epoch)

    def complete(row, slot=SLOT):
        job = row["id"]
        assert event(store,meter,job,slot=slot)["granted"]
        store.save_reply(row,RESULT,2,(3,1))
        assert event(store,meter,job,"receipt",slot=slot)["acknowledged"]
        store.finish(row,"completed")

    history = admit(None,"legacy")
    complete(history)
    assert enqueue("legacy",slots=[])["response"] == RESULT
    first = enqueue("first")
    assert enqueue("first",slots=[]).duplicate
    second = enqueue("second",b)
    assert second.position == 1 and enqueue("third").position == 2
    denied(429, enqueue, "full")
    denied(429, enqueue, "public",public=True)
    assert not query(store,"SELECT id FROM request WHERE retry_key IN ('first','second','third','full','public')")
    denied(409,admit,second,"second",b)
    denied(404,admit,first,"first",b)
    denied(404,status,first,"cancel",scope(b))
    assert status(first,"cancel") == "cancelled"
    denied(409,admit,first,"first")
    assert status(enqueue("third"),"cancel") == "cancelled"
    row = admit(second,"second",b)
    assert status(second,"cancel",scope(b)) == "cancelled"
    denied(409,event,store,meter,row["id"])
    assert operations(store,row["id"]) == []
    print("PASS historical replay, capacity, FIFO, session binding, no hold on cancellation before grant")

    def assert_blocked():
        limit = monotonic()+2
        with store.transaction() as db:
            while monotonic()<limit:
                if db.execute("""SELECT 1 FROM pg_stat_activity WHERE datname=current_database()
                        AND cardinality(pg_blocking_pids(pid)) > 0""").fetchone():
                    return
                db.execute("SELECT pg_stat_clear_snapshot()")
                sleep(.01)
        raise AssertionError("lock contention never observed")

    with ThreadPoolExecutor(2) as pool:
        t = enqueue("cancel-first")
        row = admit(t,"cancel-first")
        job = row["id"]
        with store.transaction() as db:
            assert lanes.cancel(db,scope(a),t.id).state == "cancelled"
            contender = pool.submit(denied,409,event,store,meter,job)
            assert_blocked()
        contender.result(timeout=5)
        assert not operations(store,job) and status(t) == "cancelled"
        assert not query(store,"SELECT FROM meter WHERE request_id=%s",job)

        t = enqueue("grant-first")
        row = admit(t,"grant-first")
        job = row["id"]
        real = lanes.grant
        entered, release = Event(), Event()

        def paused(*args):
            real(*args)
            entered.set()
            assert release.wait(5), "grant gate watchdog"

        with patch.object(lanes,"grant",paused):
            grant = pool.submit(event,store,meter,job)
            try:
                assert entered.wait(3)
                contender = pool.submit(status,t,"cancel")
                assert_blocked()
            finally:
                release.set()
            assert grant.result(timeout=5)["granted"] and contender.result(timeout=5) == "cancelling"
        assert status(t) == "cancelling"
        denied(409,event,store,meter,job,execution=str(uuid.uuid4()))
        denied(409,store.save_reply,row,RESULT,2,(3,1))
        assert len(operations(store,job)) == 1
        store.finish(row,"cancelled")
        store.finish(row,"cancelled")
        for _ in range(2):
            assert event(store,meter,job,"receipt",outcome="cancelled")["acknowledged"]
        assert status(t) == "cancelled"
        assert [o["status"] for o in operations(store,job)] == ["released","posted"]
    print("PASS both grant/cancel lock orderings observed in PostgreSQL, one signed settlement")

    t = enqueue("tamper")
    row = admit(t,"tamper")
    job = row["id"]
    # Deliberately misbind then restore synthetic rows in this disposable clone.
    for field,wrong,correct in [("model","other",MODEL), ("owner",b["owner"],a["owner"]),
                                ("fingerprint",digest("wrong"),digest("tamper"))]:
        for value in [wrong,correct]:
            with store.transaction() as db:
                db.execute(f"UPDATE request SET {field}=%s WHERE id=%s",(value,job))
            if value==wrong:
                denied(409,event,store,meter,job)
                assert not operations(store,job)
    store.finish(row,"cancelled")
    print("PASS no grant on mismatched model, account or request fingerprint")

    t = enqueue("retry",public=True)
    busy = admit(t,"retry")
    store.finish(busy,"tier_busy")
    assert status(t) == "tier_busy"
    t2 = enqueue("retry",public=True)
    assert t2.id != t.id and t2.deadline == t.deadline
    with ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(lambda _: admit(t2,"retry"), range(5)))
        assert len({r["id"] for r in rows}) == 1 and sum(not r["replay"] for r in rows) == 1
        row = next(r for r in rows if not r["replay"])
        job = row["id"]
        denied(409,event,store,meter,job,slot=SECOND)
        denied(401,event,store,meter,job,bad=True)
        assert not operations(store,job)
        assert all(r["granted"] for r in pool.map(lambda _:event(store,meter,job), range(5)))
        assert len(operations(store,job)) == 1
        assert store.recover(startup=True) == 0
        store.save_reply(row,RESULT,2,(3,1))
        assert status(t2,"cancel") == "running"
        assert all(r["acknowledged"] for r in pool.map(lambda _:event(store,meter,job,"receipt"),range(5)))
        list(pool.map(lambda _:store.finish(row,"completed"),range(5)))
    assert status(t2,"cancel") == "done"
    assert [o["status"] for o in operations(store,job)] == ["released","posted"]
    assert enqueue("retry",slots=[],public=True)["response"] == RESULT
    denied(404, store.replay,a,"retry",digest("retry"),scope=Scope(scope(a).owner,digest("other")))
    denied(409, store.replay,a,"retry",digest("changed"),scope=scope(a))
    print("PASS tier_busy retry, concurrent admission, slot fencing, signed duplicate grants and settlement")

    t = enqueue("after-grant",public=True)
    row = admit(t,"after-grant")
    assert event(store,meter,row["id"])["granted"]
    store.finish(row,"tier_busy")
    assert status(t) == "unknown"
    assert event(store,meter,row["id"],"receipt",outcome="failed")["acknowledged"]
    assert status(t) == "failed"
    preserved = enqueue("after-grant",public=True)
    assert preserved["replay"] and preserved["id"] == row["id"]
    print("PASS no automatic resubmission after execution followed by tier_busy")

    t = enqueue("locked")
    stuck = admit(t,"locked")
    times = []
    with store.transaction() as blocked:
        lanes.lock(blocked,stuck["id"])
        blocked.execute("SELECT FROM request WHERE id=%s FOR UPDATE",(stuck["id"],))
        for i in range(8):
            turn = "independent-"+str(i)
            started = monotonic()
            peer = enqueue(turn,b,[SECOND],public=True)
            complete(admit(peer,turn,b),SECOND)
            times.append(monotonic()-started)
    store.finish(stuck,"cancelled")
    print(f"PASS 8 independent grants and receipts with unrelated ticket and request locked, max {max(times)*1000:.1f} ms")

    t = enqueue("expired")
    row = admit(t,"expired")
    advance(600)
    denied(409,event,store,meter,row["id"])
    assert operations(store,row["id"]) == []
    assert store.recover() == 1 and status(t) == "expired"
    t = enqueue("dead")
    row = admit(t,"dead")
    job = row["id"]
    assert event(store,meter,job)["granted"]
    now += timedelta(seconds=30)
    new = LaneStore(uuid.uuid4(), clock=lambda:now)
    restarted = Store(SERVICE,lanes=new)
    with restarted.transaction() as db:
        new.queue.register(db,new.epoch)
    assert restarted.recover(startup=True) == 1 and restarted.recover(startup=True) == 0
    assert status(t) == "unknown"
    denied(409,event,restarted,meter,job)
    assert operations(store,job)[0]["status"] == "held"
    lanes,store = new,restarted
    denied(429,enqueue,"quarantine")
    assert event(store,meter,job,"receipt",outcome="interrupted",execution_retired=True,
                 final_counts=False,counters={k:0 for k in (*metering.COUNTERS,"unknown")})["acknowledged"]
    assert status(t) == "failed" and operations(store,job)[0]["status"] == "released"
    t = enqueue("late")
    row = admit(t,"late")
    assert event(store,meter,row["id"])["granted"]
    remote = LaneStore(uuid.uuid4(), clock=lambda:now)
    with store.transaction() as db:
        remote.queue.register(db, remote.epoch)
        assert remote.cancel(db,scope(a),t.id).state == "cancelling"
    assert status(t) == "cancelling"
    denied(429,enqueue,"in-flight",public=True)
    assert event(store,meter,row["id"],"receipt",outcome="cancelled")["acknowledged"]
    assert status(t) == "cancelled" and operations(store,row["id"])[-1]["status"] == "posted"
    assert query(store,"SELECT seq FROM webos_ledger.operations WHERE status='held' ORDER BY seq") == before
    assert not query(store,"SELECT FROM lane_ticket WHERE state IN ('running','unknown','claimed','dispatched','waiting')")
    print("PASS expiry, restart quarantine, retirement, delayed signed cancellation and zero new residual holds")


if __name__ == "__main__":
    with database():
        run()
