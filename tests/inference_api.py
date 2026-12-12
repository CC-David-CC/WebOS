"""Run against a disposable PostgreSQL database with two synthetic accounts."""

import asyncio
import json
import os
from uuid import uuid4

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from webos_inference import InferenceAPI, normalize, sse
from webos_inference.store import InferenceError, Store


async def test(store=None, accounts=None):
    alias = "qwen4-llm-79-gpu"
    base_request = {"model": alias, "messages": [{"role": "user", "content": "hi"}]}
    for effort in ("off", "none", "low", "high", "xhigh"):
        for controls in ({"reasoning_effort": effort}, {"chat_template_kwargs": {"reasoning_effort": effort}}):
            payload, _ = normalize({**base_request, **controls}, (alias,))
            enabled = effort not in ("off", "none")
            assert payload["chat_template_kwargs"] == {
                "preserve_thinking": True, "enable_thinking": enabled, "reasoning_effort": effort if enabled else "off"}
            assert (payload["temperature"], payload["top_p"], payload["presence_penalty"]) == (
                (1.0, .95, 0.0) if enabled else (.7, .8, 1.5))
            assert (payload["top_k"], payload["min_p"], payload["repeat_penalty"]) == (20, 0, 1)
    assert normalize(base_request, (alias,))[0]["chat_template_kwargs"]["reasoning_effort"] == "off"
    history = [*base_request["messages"], {"role": "assistant", "content": "one", "reasoning_content": "old"},
               {"role": "user", "content": "again"}, {"role": "assistant", "content": "two", "reasoning_content": "new"}]
    for keep in (True, False):
        payload, _ = normalize({**base_request, "messages": history, "preserve_thinking": keep}, (alias,))
        assert payload["chat_template_kwargs"]["preserve_thinking"] == keep
        assert payload["messages"][1]["reasoning_content"] == "old"
        assert payload["messages"][3]["reasoning_content"] == "new"
        assert history[1]["reasoning_content"] == "old"
    for controls in ({"reasoning_effort": "medium"}, {"reasoning_effort": "high", "enable_thinking": False},
                     {"preserve_thinking": 1}, {"chat_template_kwargs": {"foo": True}}, {"top_k": False}):
        try:
            normalize({**base_request, **controls}, (alias,))
        except InferenceError as error:
            assert error.status == 400
        else:
            raise AssertionError(controls)
    funded, unfunded = accounts if accounts is not None else os.environ["TEST_INFERENCE_ACCOUNTS"].split(",")
    if store is None:
        store = Store(os.environ["TEST_INFERENCE_SERVICE"])
    nonce = "Bearer rehearsal-router-credential"
    started = asyncio.Event()
    unblock = asyncio.Event()
    calls = 0

    async def backend(request):
        nonlocal calls
        assert request.headers["Authorization"] == nonce
        calls += 1
        payload = await request.json()
        proof = {"x-litellm-model-id": payload["model"]}
        command = payload["messages"][0]["content"]
        if command == "busy" or (command == "upgrade" and payload["model"] == "qwen4-example-cpu"):
            raise web.HTTPTooManyRequests()
        if command == "down":
            raise web.HTTPServiceUnavailable()
        base = {"id": "test", "created": 0, "model": payload["model"]}
        message = {"role": "assistant", "content": "completed response"}
        if command == "stream":
            message["reasoning_content"] = "test reasoning"
        stats = {"prompt_tokens": 2, "completion_tokens": 3, "total_tokens": 5}
        if not payload.get("stream"):
            return web.json_response(headers=proof, data={**base, "choices": [{"message": message, "finish_reason": "stop"}]})
        assert payload["stream_options"]["include_usage"]
        response = web.StreamResponse(headers={**proof, "Content-Type": "text/event-stream"})
        await response.prepare(request)
        await response.write(sse({**base, "choices": [{"delta": message}]}))
        if command == "function test":
            for i in (1, 0):
                for fn in ({"name": "lookup", "arguments": "{"}, {"arguments": "}"}):
                    delta = {"index": i, "function": fn}
                    if "name" in fn:
                        delta.update(type="function", id=f"call_{i}")
                    await response.write(sse({**base, "choices": [{"delta": {"tool_calls": [delta]}}]}))
        if command == "disconnect":
            started.set()
            await unblock.wait()
        finish = "tool_calls" if command == "function test" else "stop"
        await response.write(sse({**base, "choices": [{"delta": {}, "finish_reason": finish}]}))
        await response.write(sse({**base, "choices": [], "usage": stats}))
        await response.write(b"data: [DONE]\n\n")
        return response

    credit = {"label": "flat-api-test-" + uuid4().hex[:12]}
    token = store.manage(funded, "create-key", credit)["secret"]
    poor_token = store.manage(unfunded, "create-key", credit)["secret"]
    assert token not in json.dumps(store.manage(funded, "list-keys", {}))
    headers = {"Authorization": "Bearer " + token}
    router = web.Application()
    router.router.add_post("/v1/chat/completions", backend)
    async with TestClient(TestServer(router)) as upstream:
        api = InferenceAPI(store, str(upstream.make_url("/v1")), nonce.split()[1], {name: {"deployments": [name]} for name in ("qwen4-example-cpu", "qwen4-example-gpu")})
        app = web.Application()
        api.register(app)
        async with TestClient(TestServer(app)) as client:
            async def send(message, retry=None, *, api_key=token, **extra):
                request_headers = {"Authorization": "Bearer " + api_key}
                if retry:
                    request_headers["Idempotency-Key"] = retry
                return await client.post("/v1/chat/completions", headers=request_headers,
                                         json={"model": "qwen4-example-cpu", "messages": [
                                             {"role": "user", "content": message}], **extra})

            result = await client.get("/v1/models")
            assert result.status == 401
            result = await client.get("/v1/models", headers=headers)
            assert [m["id"] for m in (await result.json())["data"]] == ["qwen4-example-cpu", "qwen4-example-gpu"]
            result = await client.post("/v1/chat/completions", headers={"Authorization": "Bearer " + poor_token},
                                       json={"model": "qwen4-example-gpu", "messages": [{"role": "user", "content": "test"}]})
            assert result.status == 402 and calls == 0

            result = await send("prompt", "json")
            assert result.status == 200, await result.text()
            first = result.headers["X-Request-ID"]
            assert (await result.json())["choices"][0]["message"]["content"] == "completed response"
            async with await send("prompt", "json", api_key=poor_token) as unrelated:
                refusal = await unrelated.json()
                assert unrelated.status == 402 and "error" in refusal and "choices" not in refusal and calls == 1
            result = await send("prompt", "json")
            assert result.status == 200 and result.headers["X-Request-ID"] == first and calls == 1
            assert (await result.json())["choices"][0]["message"]["content"] == "completed response"
            assert (await send("different", "json")).status == 409
            assert (await send("multiple", n=2)).status == 400
            assert (await send("down")).status == 503
            busy = await send("busy", "wait")
            assert busy.status == 429 and busy.headers["Retry-After"]
            assert (await send("busy", "wait")).status == 429
            assert (await send("different", "wait")).status == 409

            upgrade = await send("upgrade", "upgrade")
            assert upgrade.status == 429
            upgrade = await send("upgrade", "explicit", model="qwen4-example-gpu")
            assert upgrade.status == 200 and (await upgrade.json())["model"] == "qwen4-example-gpu"
            result = await send("stream", "stream", stream=True, stream_options={"include_usage": True})
            stream_id = result.headers["X-Request-ID"]
            wire = await result.text()
            assert "prompt_tokens" in wire and "[DONE]" in wire and "test reasoning" in wire
            result = await send("stream", "stream", stream=True, stream_options={"include_usage": True})
            replay = await result.text()
            assert result.headers["X-Request-ID"] == stream_id and "[DONE]" in replay and "test reasoning" in replay

            result = await send("disconnect", "disconnect", stream=True)
            await started.wait()
            await result.content.readline()
            result.close()
            await asyncio.sleep(.05)
            unblock.set()
            for _ in range(100):
                rows = [row for row in store.manage(funded, "list-requests", {})["requests"]
                        if row["key_label"] == credit["label"]]
                if all(row["status"] != "running" for row in rows):
                    break
                await asyncio.sleep(.03)
            cancelled = next(row for row in rows if row["id"] == result.headers["X-Request-ID"])
            assert cancelled["status"] == "cancelled" and cancelled["cc"] == 0, cancelled

            rows = {row["id"]: row for row in rows}
            assert rows[first]["input_tokens"] is None
            assert (rows[stream_id]["input_tokens"], rows[stream_id]["output_tokens"]) == (2, 3)
            assert rows[stream_id]["input_messages"] == 1 and rows[stream_id]["output_messages"] == 1
            assert rows[stream_id]["input_chars"] == 6 and rows[stream_id]["output_chars"] == 32
            assert sum(r["cc"] for r in rows.values()) == 3
            options = {"tools": [{"type": "function", "function": {"name": "lookup", "parameters": {"type": "object"}}}],
                       "tool_choice": "auto", "parallel_tool_calls": True, "stream": True}
            result = await send("function test", "tool-call", **options)
            assert "[DONE]" in await result.text()
            tool_id = result.headers["X-Request-ID"]
            message = store.manage(funded, "get-transcript", {"id": tool_id})["response"]["choices"][0]["message"]
            assert [c["id"] for c in message["tool_calls"]] == ["call_0", "call_1"]
            assert all(c["function"] == {"name": "lookup", "arguments": "{}"} for c in message["tool_calls"])
            replay = await send("function test", "tool-call", **options)
            events = [json.loads(l[5:]) for l in (await replay.text()).splitlines() if l.startswith("data: {")]
            assert [c["index"] for c in events[0]["choices"][0]["delta"]["tool_calls"]] == [0, 1]
            history = [{"role": "user", "content": "continue"}, message,
                       {"role": "tool", "tool_call_id": "call_0", "content": "OK"},
                       {"role": "tool", "tool_call_id": "call_1", "content": [{"type": "text", "text": "OK"}]}]
            assert (await send("", messages=history)).status == 200
            assert (await send("", messages=history[:-1])).status == 400
            assert store.manage(funded, "get-transcript", {"id": first})["messages"][0]["content"] == "prompt"
            try:
                store.manage(unfunded, "get-transcript", {"id": first})
            except InferenceError as error:
                assert error.status == 404
            else:
                raise AssertionError("Cross-account transcript read")
            store.manage(unfunded, "delete-transcript", {"id": first})
            assert store.manage(funded, "get-transcript", {"id": first})
            store.manage(funded, "delete-transcript", {"id": first})
            assert (await send("prompt", "json")).status == 410
            store.manage(funded, "delete-transcripts", {})
            assert all(not row["transcript"] for row in store.manage(funded, "list-requests", {})["requests"])

        key = store.authenticate(token)
        messages = [{"role": "user", "content": "restart"}]
        generated = store.admit(key, "qwen4-example-cpu", messages, 7, None, None)
        store.save_reply(generated, {"choices": [], "model": "qwen4-example-cpu"}, 5, (4, 5))
        abandoned = store.admit(key, "qwen4-example-gpu", messages, 7, None, None)
        assert store.recover(startup=True) == 2
        assert store.recover(startup=True) == 0
        with store.transaction() as db:
            receipts = db.execute("""
                SELECT status, amount, transfer_fee FROM webos_ledger.operations
                WHERE reference IN (%s,%s,%s,%s)
                """, tuple("gpu:" + str(id) for id in (first, stream_id, generated["id"], abandoned["id"]))).fetchall()
            assert sorted((r["status"], r["amount"], r["transfer_fee"]) for r in receipts) == [
                ("posted", 1, 0), ("posted", 1, 0), ("posted", 1, 0), ("released", 1, 0)]
        store.manage(funded, "revoke-key", {"id": str(key["id"])})
        try:
            store.authenticate(token)
        except InferenceError as error:
            assert error.status == 401
        else:
            raise AssertionError("Revoked API key authenticated")
    print("Passed models, auth, billing, retries, streaming, failure/refund, isolation, deletion and recovery.")
    return credit["label"]


if __name__ == "__main__":
    asyncio.run(test())
