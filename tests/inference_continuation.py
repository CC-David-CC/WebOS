"""Replay signed append-only usage in a disposable local PostgreSQL fixture."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
import os
import secrets
from uuid import uuid4

from webos_inference.metering import Metering, reported_output, sign
from webos_inference.store import InferenceError, Store


def check_continuations(store, meter, group, slot, keys, replays=()):
    # These counts are from the serving loop's byte-tokenizer fixture. The tool
    # opener was inserted by the server. The model generated 12 + 25 tokens.
    proof = dict(v=1, steps=[dict(kind="tool_choice", kept=12, dropped=0, inserted=32)], tail=25, reported=69)
    receipt = dict(
        single_leg=False,
        append_only=proof,
        outcome="stop",
        counters=dict(resident=1, host_ram=0, local_disk=0, evaluated=3, accepted=37, unknown=0),
        native_instance="fixture",
        native_request="local",
    )

    def signed(row, op, body, wrong_key=False):
        payload = dict(body, slot=slot, request=str(row["id"]), execution=str(row["id"]))
        secret = b"wrong" if wrong_key else meter.slots[slot][1]
        return meter.event(store, op, payload, sign(secret, op, payload))

    def grant(limit=128):
        request = str(uuid4())
        row = store.admit(
            keys[0],
            group,
            [{"role": "user", "content": "fixture"}],
            limit,
            request,
            sha256(request.encode()).digest(),
            meter_order=(meter.tariff, [group], limit),
        )
        assert signed(row, "authorize", dict(inputs=4, outputs=limit))["granted"]
        return row

    def complete(row, count):
        result = dict(
            model=group,
            choices=[dict(message=dict(role="assistant", content="ok"), finish_reason="stop")],
            usage=dict(prompt_tokens=4, completion_tokens=count),
        )
        store.save_reply(row, result, 2, (4, count))
        store.finish(row, "completed")

    def audit(row, expected=None, status="completed"):
        with store.transaction() as db:
            record = db.execute(
                """
                SELECT r.status,r.cc,o.settled_at,m.accepted,m.evaluated,m.resident,
                       (3*(t.fresh+t.input_premium)+m.accepted*(t.accepted+t.output_premium)+999)/1000 AS price
                FROM request r JOIN meter m ON m.request_id=r.id JOIN meter_order o ON o.request_id=r.id
                JOIN token_rate t ON t.tariff=m.tariff AND t.worker_group=o.worker_group WHERE r.id=%s
                """,
                (row["id"],),
            ).fetchone()
            charges = db.execute(
                """SELECT status,amount FROM webos_ledger.operations
                WHERE reference IN ('inference-hold:'||%s,'gpu:'||%s) ORDER BY seq""",
                (str(row["id"]), str(row["id"])),
            ).fetchall()
        if expected is None:
            assert record["cc"] == 0 and record["settled_at"] is None
            assert [c["status"] for c in charges] == ["held"]
        else:
            assert record["status"] == status and record["settled_at"] is not None
            assert (record["resident"], record["evaluated"], record["accepted"]) == (1, 3, expected)
            assert [c["status"] for c in charges] == ["released", "posted"]
            assert charges[-1]["amount"] == record["cc"] == record["price"] > 0

    row = grant()
    complete(row, 69)
    try:
        signed(row, "receipt", receipt, wrong_key=True)
    except InferenceError:
        pass
    else:
        raise AssertionError("Unsigned receipt accepted")
    audit(row)
    for key, value in (
        ("single_leg", True),
        ("final_counts", False),
        ("append_only", None),
        ("append_only", {}),
        ("outcome", "unclassified"),
    ):
        assert "review" in signed(row, "receipt", dict(receipt, **{key: value}))
    for key, value in (
        ("v", True),
        ("v", 2),
        ("tail", -1),
        ("tail", 25.0),
        ("reported", 70),
        ("steps", []),
        ("steps", proof["steps"] * 4),
        ("extra", 1),
    ):
        assert "review" in signed(row, "receipt", dict(receipt, append_only=dict(proof, **{key: value})))
    for key, value in (
        ("kind", "retry"),
        ("kept", 11),
        ("inserted", 0),
        ("inserted", False),
        ("dropped", 2),
        ("extra", 0),
    ):
        bad = deepcopy(receipt)
        bad["append_only"]["steps"][0][key] = value
        assert "review" in signed(row, "receipt", bad)
    for count in (0, 36, 38, 69):
        bad = deepcopy(receipt)
        bad["counters"]["accepted"] = count
        assert "review" in signed(row, "receipt", bad)
    audit(row)
    with ThreadPoolExecutor(max_workers=4) as pool:
        replies = list(pool.map(lambda _: signed(row, "receipt", receipt), range(4)))
    assert replies == [{"acknowledged": True}] * 4
    audit(row, 37)
    assert "review" in signed(row, "receipt", dict(receipt, native_request="different"))
    audit(row, 37)

    # A held stop is excluded. A second pass may itself extend the prefix.
    more = deepcopy(receipt)
    more["append_only"].update(
        steps=[
            dict(kind="budget", kept=6, inserted=12, dropped=0),
            dict(kind="tool_choice", kept=6, inserted=19, dropped=1),
        ]
    )
    assert reported_output(more) == 69
    for actual in (more, *replays):
        row = grant()
        assert signed(row, "receipt", actual) == {"acknowledged": True}
        audit(row)
        complete(row, actual["append_only"]["reported"])
        audit(row, actual["counters"]["accepted"])

    row = grant()
    assert signed(row, "receipt", dict(receipt, outcome="cancelled")) == {"acknowledged": True}
    store.finish(row, "cancelled")
    audit(row, 37, "cancelled")

    for limit, output, review in ((68, 68, "limit_mismatch"), (128, 70, None)):
        row = grant(limit)
        complete(row, output)
        assert signed(row, "receipt", receipt).get("review") == review
        audit(row)
        if not review:
            with store.transaction() as db:
                assert db.execute(
                    """SELECT 1 FROM meter_diagnostic
                    WHERE request_id=%s AND reason='completion_mismatch'""",
                    (row["id"],),
                ).fetchone()


if __name__ == "__main__":
    store = Store(os.environ["TEST_INFERENCE_SERVICE"])
    with store.transaction() as db:
        fixture = db.execute(
            "SELECT current_database() AS name, inet_server_addr() IS NULL AS local"
        ).fetchone()
        if not __debug__ or not fixture["local"] or not fixture["name"].startswith("webos_qa_"):
            raise RuntimeError("Use a disposable local WebOS QA database with assertions enabled.")
        keys = db.execute(
            """SELECT id, owner, label FROM api_key WHERE revoked_at IS NULL LIMIT 1"""
        ).fetchall()
    group, slot = "qwen4-llm-49-gpu", "fixture-slot"
    meter = Metering(store.active_tariff(), secrets.token_bytes(32), {slot: (group, secrets.token_bytes(32))})
    check_continuations(store, meter, group, slot, keys)
    print("Verified signed continuations, concurrent duplicates, hold checks and cancellation.")
