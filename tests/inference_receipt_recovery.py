"""Check late worker checkpoints against the wallet in a disposable, funded database."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from webos_inference.metering import COUNTERS, goal_usage, sign


def check_checkpoint_recovery(store, meter, group, slot, owner):
    key = meter.slots[slot][1]
    results = []
    with store.transaction() as db:
        rates = db.execute("SELECT * FROM token_rate WHERE tariff=%s AND worker_group=%s",
                           (meter.tariff, group)).fetchone()
    conflicting_cases = ("partial first", "final first", "different native process", "lower output",
                         "concurrent deliveries")
    for case in (*conflicting_cases, "compatible late checkpoint", "unusable checkpoints", "already posted"):
        job, execution = uuid4(), uuid4()
        binding = dict(request=str(job), execution=str(execution), slot=slot)
        with store.transaction() as db:
            db.execute("INSERT INTO request(id,owner,model,status,input_messages,input_chars) "
                       "VALUES(%s,%s,%s,'running',1,1)", (job, owner, group))
            meter.order(db, job, meter.tariff, [group], 12)

        def event(operation, body):
            return meter.event(store, operation, body, sign(key, operation, body))

        def finish():
            with store.transaction() as db:
                meter.finish(db, job, "cancelled")

        def balance():
            with store.transaction() as db:
                return db.execute("""
                    SELECT r.cc, o.settled_at IS NOT NULL AS settled,
                        (SELECT count(*) FROM webos_ledger.operations
                          WHERE reference='inference-hold:'||r.id AND status='held') AS holds,
                        (SELECT count(*) FROM webos_ledger.operations
                          WHERE reference='gpu:'||r.id AND status='posted' AND transfer_fee=0) AS charges,
                        (SELECT count(*) FROM meter_diagnostic WHERE request_id=r.id
                          AND reason='conflicting_receipt') AS conflicts
                    FROM request r JOIN meter_order o ON o.request_id=r.id WHERE r.id=%s
                    """, (job,)).fetchone()

        assert event("authorize", dict(binding, inputs=36, outputs=12))["granted"]
        final_counts = dict(resident=2, host_ram=4, local_disk=8, evaluated=18, accepted=7, unknown=0)
        expected_cc = (4 * rates["ram"] + 8 * rates["disk"] + 18 * (rates["fresh"] + rates["input_premium"])
                       + 7 * (rates["accepted"] + rates["output_premium"]) + 999) // 1000
        final = dict(binding, native_instance=str(uuid4()), native_request=str(uuid4()),
                     single_leg=True, outcome="cancelled", counters=final_counts)
        partial = dict(final, outcome="interrupted", final_counts=False,
                       counters=dict(final_counts, accepted=5, evaluated=13))
        # The second observation has the same aggregate input. Moving tokens
        # between disk and resident still conflicts with their witnessed source.
        disputed = dict(final, counters=dict(final_counts, local_disk=4, resident=6))
        ok = {"acknowledged": True}
        held = dict(acknowledged=True, review="unclassified")
        conflict = dict(acknowledged=True, review="conflicting_receipt")
        if case == "different native process":
            disputed = dict(final, native_instance=str(uuid4()))
        if case == "lower output":
            disputed = dict(final, counters=dict(final_counts, accepted=3))
        if case in conflicting_cases:
            if case == "concurrent deliveries":
                start = Barrier(2)
                def deliver(body):
                    start.wait(timeout=5)
                    return event("receipt", body)
                with ThreadPoolExecutor(max_workers=2) as threads:
                    partial_ack, final_ack = threads.map(deliver, (partial, disputed))
                assert (partial_ack, final_ack) in ((held, conflict), (conflict, ok))
                finish()
            elif case == "final first":
                assert event("receipt", disputed) == ok
                assert event("receipt", partial) == conflict
                finish()
            else:
                assert event("receipt", partial) == held
                finish()
            for _ in range(2):
                assert event("receipt", disputed) == conflict
            before = balance()
            assert before == dict(cc=0, settled=False, holds=1, charges=0, conflicts=1), before
        elif case == "compatible late checkpoint":
            assert event("receipt", final) == ok
            for _ in range(2):
                assert event("receipt", partial) == held
            finish()
        elif case == "unusable checkpoints":
            for observation in (dict(partial, native_request=None), dict(partial, single_leg=False),
                                dict(partial, counters=dict(final_counts, unknown=1)),
                                dict(partial, counters=dict(final_counts, evaluated=36, accepted=12))):
                assert event("receipt", observation) == held
            finish()
        else:
            finish()
            assert event("receipt", final) == ok
            before = balance()
            later = dict(partial, counters=dict(final_counts, accepted=9))
            for _ in range(2):
                assert event("receipt", later) == conflict
            after = balance()
            assert after == dict(before, conflicts=1), (before, after)
            assert after["settled"] and after["charges"] == 1 and after["holds"] == 0 and after["cc"] == expected_cc, after
            results.append(dict(case=case, request=str(job), **after))
            continue

        for _ in range(2):
            assert event("receipt", final) == ok
        after = balance()
        assert after["settled"] and after["holds"] == 0 and after["charges"] == 1 and after["cc"] == expected_cc, after
        assert after["conflicts"] == int(case in conflicting_cases), after
        result = dict(case=case, request=str(job), **after)
        if case in conflicting_cases:
            result["before_correction"] = before
        results.append(result)
    return results


def check_worker_retirement(store, meter, group, slot, owner):
    key = meter.slots[slot][1]
    results = []
    for case in ("death before terminal", "death after terminal", "zero witnessed tokens",
                 "stored reply without final receipt", "final receipt already saved"):
        job, attempt, goal = uuid4(), uuid4(), uuid4()
        binding = dict(request=str(job), execution=str(attempt), slot=slot)
        def deliver(op, payload):
            return meter.event(store, op, payload, sign(key, op, payload))
        with store.transaction() as db:
            db.execute("INSERT INTO request(id,owner,model,status,input_messages,input_chars) "
                       "VALUES(%s,%s,%s,'running',1,1)", (job, owner, group))
            meter.order(db, job, meter.tariff, [group], 12, goal=goal)
        grant = deliver("authorize", dict(binding, inputs=36, outputs=12))
        assert grant["granted"] and grant["ceiling_cc"] > 0
        counts = dict(resident=13, host_ram=0, local_disk=0, evaluated=22, accepted=9, unknown=0)
        final = dict(binding, outcome="stop", native_instance=str(uuid4()), native_request=str(uuid4()),
                     counters=counts, single_leg=True)
        lost = dict(final, outcome="interrupted", final_counts=False, execution_retired=True)
        if case == "zero witnessed tokens":
            lost.update(native_request=None, counters=dict.fromkeys(counts, 0))
        complete = case in ("stored reply without final receipt", "final receipt already saved")
        def finish():
            with store.transaction() as db:
                if complete:
                    db.execute("UPDATE request SET status='generated',input_tokens=35,output_tokens=9 "
                               "WHERE id=%s AND status='running'", (job,))
                meter.finish(db, job, "completed" if complete else "cancelled")
        ok = {"acknowledged": True}
        if case == "final receipt already saved":
            assert deliver("receipt", final) == ok
        if case == "death after terminal":
            finish()
        for _ in range(2):
            assert deliver("receipt", lost)["acknowledged"] is True
        finish()
        for _ in range(2):
            late = deliver("receipt", final)
            if case != "final receipt already saved":
                assert late == dict(acknowledged=True, review="conflicting_receipt")
        with store.transaction() as db:
            row = db.execute("""
                SELECT r.cc, o.settled_at IS NOT NULL AS settled, m.ceiling,
                  (SELECT count(*) FROM webos_ledger.operations WHERE reference='gpu:'||r.id AND status='posted') AS posts,
                  (SELECT count(*) FROM webos_ledger.operations WHERE reference='inference-hold:'||r.id
                      AND status='released' AND amount=m.ceiling) AS released,
                  (SELECT count(*) FROM webos_ledger.operations WHERE reference='inference-hold:'||r.id AND status='held') AS holds
                FROM request r JOIN meter_order o ON o.request_id=r.id JOIN meter m ON m.request_id=r.id WHERE r.id=%s
                """,(job,)).fetchone()
        assert row["settled"] and row["released"] == 1 and row["holds"] == 0 and row["ceiling"] == grant["ceiling_cc"]
        if case == "final receipt already saved":
            assert row["posts"] == 1 and row["cc"] > 0
        else:
            assert row["posts"] == row["cc"] == 0
        totals = goal_usage(store, owner, goal)
        assert totals["pending"] == 0 and totals["requests"] == 1 and totals["cc"] == row["cc"]
        assert all(totals[k] == (counts[k] if case == "final receipt already saved" else 0) for k in COUNTERS)
        results.append(dict(case=case, request=str(job), **row))
    return results
