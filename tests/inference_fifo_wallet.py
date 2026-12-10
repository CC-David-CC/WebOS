"""Check queue order and CC settlement on one physical worker with four clients."""
import asyncio
from contextlib import AsyncExitStack
import json
from uuid import uuid4

from aiohttp import ClientSession, web
from aiohttp.test_utils import TestClient, TestServer
import bridge


def emit(case, **fields):
    print(json.dumps({"case": case, **fields}), flush=True)


def answer_text(response):
    return "".join(c.get("text", "") for i in response.get("output", []) for c in i.get("content", [])).strip().rstrip(".")


async def run(store, gate, account_key, model):
    """Run through the Responses bridge, a funded disposable wallet and one native worker."""
    assert len(gate.worker_groups[model]["deployments"]) == 1
    head_limit = 800 if model.endswith("-gpu") else 450
    app = web.Application()
    gate.register(app)
    labels = ("head", "first", "middle", "last", "overflow")
    threads = {name: str(uuid4()) for name in labels}
    retries = {name: str(uuid4()) for name in labels}
    turns = {name: str(uuid4()) for name in labels}
    goal = str(uuid4())
    owner = {"Authorization": "Bearer " + account_key}
    messages = [
        {"role": "user", "content": "QCodex saved tip v1 " + str(uuid4()) + "\nSeven and nine are the two values."},
        {"role": "assistant", "content": "Ready."},
        {"role": "developer", "content": "<side_conversation>Use the original chat.</side_conversation>"},
        {"role": "user", "content": "Side conversation boundary.\nStart a side question."},
    ]
    prompts = {
        "head": "Count from 1 through 1000 in decimal numerals, one number per line. Start now.",
        "first": "Add the two values. Reply with just the number.",
        "middle": "What is the smaller value? Reply with just the number.",
        "last": "Multiply the two values. Reply with just the number.",
        "overflow": "Which value is larger?",
    }

    def accounting():
        with store.transaction() as db:
            rows = db.execute("""
                SELECT r.retry_key,r.id::text,r.cc,r.status,o.receipt,o.worker_group,o.worker_slot,
                    o.settled_at IS NOT NULL AS settled, m.ceiling,
                    (SELECT count(*) FROM webos_ledger.operations WHERE reference='gpu:'||r.id AND status='posted') AS posts,
                    (SELECT coalesce(sum(transfer_fee),0) FROM webos_ledger.operations WHERE reference='gpu:'||r.id) AS fees,
                    (SELECT count(*) FROM webos_ledger.operations WHERE reference='inference-hold:'||r.id AND status='held') AS holds
                FROM request r JOIN meter_order o ON o.request_id=r.id LEFT JOIN meter m ON m.request_id=r.id
                WHERE r.retry_key=ANY(%s)""", (list(retries.values()),)).fetchall()
            assert len(rows) == len({row["retry_key"] for row in rows})
            return {row["retry_key"]: row for row in rows}

    with store.transaction() as db:
        rates = db.execute("SELECT * FROM token_rate WHERE tariff=%s AND worker_group=%s",
                           (gate.meter.tariff, model)).fetchone()
    async with AsyncExitStack() as stack:
        gateway = await stack.enter_async_context(TestClient(TestServer(app, handler_cancellation=True)))
        outer = bridge.application(str(gateway.make_url("/v1")))
        api = await stack.enter_async_context(TestClient(TestServer(outer, handler_cancellation=True)))
        sessions = {name: await stack.enter_async_context(ClientSession()) for name in labels}

        async def post(name):
            return await sessions[name].post(
                api.make_url("/v1/responses"),
                headers={**owner, "Idempotency-Key": retries[name]},
                json={
                    "model": model, "input": [*messages, {"role": "user", "content": prompts[name]}],
                    "stream": name == "head", "max_output_tokens": head_limit if name == "head" else 16, "temperature": 0,
                    "client_metadata": {"thread_id": threads[name], "turn_id": turns[name], "webos_goal_id": goal},
                })

        async def wait_for_queue(expected):
            for _ in range(120):
                async with gateway.get("/v1/tip-queue", headers=owner) as response:
                    assert response.status == 200
                    observed = (await response.json())["requests"]
                if [r.get("thread") for r in observed] == [threads[name] for name in expected]:
                    assert all(r["tier"] == model for r in observed)
                    assert [r["state"] for r in observed] == ["generating" if name == "head" else "waiting" for name in expected]
                    return
                await asyncio.sleep(.05)
            raise RuntimeError(("Waiters did not reach the expected order", expected, observed))

        head = await post("head")
        assert head.status == 200, (head.status, await head.text())
        stack.callback(head.close)
        async for line in head.content:
            if line.startswith(b"data:") and b'"response.output_text.delta"' in line:
                break
        else:
            raise RuntimeError("The head request ended before its first output")
        tasks = {}
        async def cancel_outstanding():
            for task in tasks.values():
                if not task.done():
                    task.cancel()
            await asyncio.gather(*tasks.values(), return_exceptions=True)
        stack.push_async_callback(cancel_outstanding)
        for index, name in enumerate(("first", "middle", "last"), 2):
            tasks[name] = asyncio.create_task(post(name))
            await wait_for_queue(labels[:index])
        # A client may retry while its first response is still pending.
        # Its existing place in this full queue must survive the duplicate.
        async with await post("first") as duplicate:
            error = (await duplicate.json())["error"]
            assert duplicate.status == 409 and error.get("code") == "request_running", (duplicate.status, error)
        await wait_for_queue(labels[:4])
        overflow = await post("overflow")
        async with overflow:
            reason = (await overflow.json())["error"]
            assert overflow.status == 429 and reason.get("code") == "account_busy", (overflow.status, reason)
        emit("four side requests visible in admission order", group=model, waiting=["first", "middle", "last"],
             head="generating", fifth_status=429, fifth_reason=reason["code"])
        tasks["middle"].cancel()
        await asyncio.gather(tasks["middle"], return_exceptions=True)
        await sessions["middle"].close()
        await wait_for_queue(("head", "first", "last"))
        head.close()
        await sessions["head"].close()
        completed = {}
        for name, expected in (("first", "16"), ("last", "63")):
            response = await asyncio.wait_for(tasks[name], 90)
            async with response:
                data = await response.json()
                answer = answer_text(data)
                assert response.status == 200 and answer == expected, (name, response.status, answer)
                completed[name] = (response.headers["X-Request-ID"], answer)
        await wait_for_queue(())
        async with await post("first") as replay:
            saved = await replay.json()
            answer = answer_text(saved)
            assert replay.status == 200 and (replay.headers["X-Request-ID"], answer) == completed["first"]
        emit("one request retried while waiting and after completion", request=completed["first"][0],
             in_flight_status=409, replay_status=200, saved_answer=completed["first"][1])
        for _ in range(120):
            rows = await asyncio.to_thread(accounting)
            if len(rows) == 4 and all(r["settled"] for r in rows.values()):
                break
            await asyncio.sleep(.1)
        assert set(rows) == {retries[n] for n in labels[:4]}, rows.keys()
        recorded = []
        total = 0
        for name in labels[:4]:
            row = rows[retries[name]]
            assert row["settled"] and row["holds"] == row["fees"] == 0
            assert row["status"] == ("cancelled" if name in ("middle", "head") else "completed")
            if name in completed:
                assert row["id"] == completed[name][0]
            receipt = row["receipt"] or {}
            if name == "middle":
                assert row["posts"] == row["cc"] == 0 and not receipt.get("native_request")
                emit("middle waiter cancelled before dispatch", request=row["id"], group=model, cc=0, open_holds=0)
                continue
            counts = receipt["counters"]
            assert row["worker_group"] == model and 0 < counts["accepted"] and not counts["unknown"]
            if name == "head":
                assert counts["accepted"] < head_limit
            units = (counts["host_ram"]*rates["ram"] + counts["local_disk"]*rates["disk"]
                     + counts["evaluated"]*(rates["fresh"]+rates["input_premium"])
                     + counts["accepted"]*(rates["accepted"]+rates["output_premium"]))
            assert 0 < row["cc"] == (units + 999)//1000 <= row["ceiling"] and row["posts"] == 1
            total += row["cc"]
            recorded.append(receipt["native_request"])
            emit("FIFO " + name, group=model, slot=row["worker_slot"], request=row["id"], cc=row["cc"],
                 native=receipt["native_request"], instance=receipt["native_instance"], status=row["status"],
                 thread=threads[name], turn=turns[name], counts=counts)
        async with gateway.get("/v1/goal-usage", headers=owner, params={"goal": goal}) as response:
            report = await response.json()
            assert response.status == 200 and report["cc"] == total and report["pending"] == 0, report
            assert report["requests"] == len(rows)
        emit("expected native order", native_order=recorded, observed_answers=["16", "63"], synthetic_cc=total,
             goal_requests=report["requests"], open_holds=0, transfer_fees=0)
