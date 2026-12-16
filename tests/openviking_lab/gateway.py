"""Local lab only. Optional isolated meter, actual PostgreSQL directory and Files, real WebOS launch handlers."""

import hmac, json, secrets, sys
from pathlib import Path
from types import SimpleNamespace
from aiohttp import web, ClientSession
import ai_chat_sso
from open_webui_sso import OpenWebUI
from webos_weather import install

base = Path(__file__).resolve().parents[2]
origin = "http://127.0.0.1:38141"
from principals import users, issuer, store

ai = ai_chat_sso.AIChat(issuer, origin, "credentials/ai-chat-key")
ai.wordcraft.access.store = store
ui = OpenWebUI(issuer, "http://127.0.0.1:5187", "credentials/open-webui-key", None)
keys = {p.sub: secrets.token_hex() for p in users.values()}
metered = "--metered" in sys.argv
if metered:
    from webos_inference.store import Store

    ui.store = Store("labinfer")
else:
    ui.credential = lambda sub: keys[sub]
app = web.Application()
ai.register(app, SimpleNamespace(billing="lab", routes=["ai-chat"]))
app.router.add_post("/internal-open-webui/session", ui.exchange)
app.router.add_post("/internal-open-webui/context", ui.context)
install(app)
nonce = Path("nonce")
if not nonce.exists():
    nonce.write_text(secrets.token_hex())


async def account(req):
    if (
        req.headers.get("Origin") != origin
        or req.headers.get("X-Lab") != nonce.read_text()
    ):
        raise web.HTTPForbidden()
    data = await req.json()
    principal = users[req.match_info["user"]]
    if data["operation"] == "launch":
        reply = (ai if data["resource"] == "ai-chat" else ui).issue(principal, data)
    elif data["operation"].startswith("assistant-"):
        reply = ai.assistant.dispatch(principal, data)
    else:
        reply = ai.wordcraft.access.dispatch(principal, data, ai.wordcraft.access.store)
    return web.json_response(reply)


async def desktop(req):
    appid = req.match_info["app"]
    name = req.match_info["user"]
    if req.match_info["nonce"] != nonce.read_text():
        raise web.HTTPForbidden()
    html = (
        Path("test.html")
        .read_text()
        .replace("APPID", appid)
        .replace("USERNAME", name)
        .replace("SUBJECT", users[name].sub)
        .replace("LABKEY", nonce.read_text())
    )
    return web.Response(
        text=html, content_type="text/html", headers={"Referrer-Policy": "no-referrer"}
    )


async def source(req):
    path = req.match_info["name"]
    if path == "desktop":
        p = base / "platform/desktop/active-system/desktop-apps.js"
    else:
        p = base / "apps" / path / "webos/app.mjs"
    return web.Response(text=p.read_text(), content_type="text/javascript")


app.router.add_get("/source/{name:desktop|open-webui|ai-chat}", source)
app.router.add_post("/lab/{user}", account)
app.router.add_get("/lab/{nonce}/{user}/{app:ai-chat|open-webui}", desktop)


async def model(body):
    msg = str(body["messages"])
    markers = [s for s in ("PEBBLE-742", "MAPLE-624", "INDIGO-913") if s in msg]
    assert len(markers) <= 1 and msg.count("Quoted evidence") <= 1
    print(
        "generation", len(msg), len(markers), msg.count("Quoted evidence"), flush=True
    )
    if "LAB_TOOL_TEST" in msg:
        # Scripted SSE exercises WebUI's real tool runner and follow-up request.
        followup = any(m["role"] == "tool" for m in body["messages"])
        assert msg.count("Quoted evidence") == 1
        if followup:
            assert "42" in str([m for m in body["messages"] if m["role"] == "tool"])
            delta = {"content": "Confirmed calculation 42"}
        else:
            name = "webos_calculator_calculate"
            assert any(t["function"]["name"] == name for t in body.get("tools", []))
            delta = {
                "tool_calls": [
                    {
                        "index": 0,
                        "id": "call_calc",
                        "type": "function",
                        "function": {
                            "name": name,
                            "arguments": json.dumps({"expression": "6*7"}),
                        },
                    }
                ]
            }
        frames = []
        for part, reason in [(delta, None), ({}, "stop" if followup else "tool_calls")]:
            frames.append(
                "data: "
                + json.dumps(
                    {
                        "id": "chatcmpl-lab",
                        "object": "chat.completion.chunk",
                        "model": body["model"],
                        "choices": [
                            {"index": 0, "delta": part, "finish_reason": reason}
                        ],
                    }
                )
                + "\n\n"
            )
        return web.Response(
            text="".join(frames) + "data: [DONE]\n\n", content_type="text/event-stream"
        )
    body.update(
        model="local",
        temperature=0,
        max_tokens=256,
        chat_template_kwargs=dict(enable_thinking=False),
    )
    async with ClientSession() as client:
        async with client.post(
            "http://127.0.0.1:19135/v1/chat/completions", json=body
        ) as raw:
            content = await raw.read()
            if raw.content_type == "application/json":
                print("usage", json.loads(content).get("usage", {}), flush=True)
            return web.Response(
                status=raw.status, body=content, content_type=raw.content_type
            )


async def api(req):
    if (
        req.headers.get("Authorization", "").removeprefix("Bearer ")
        not in keys.values()
    ):
        raise web.HTTPUnauthorized()
    if req.path == "/v1/models":
        return web.json_response(
            dict(
                object="list",
                data=[
                    dict(
                        id="qwen4-lab-gpu",
                        object="model",
                        owned_by="webos",
                        webos=dict(
                            kind="worker_group",
                            schema=1,
                            hardware="Lab",
                            vision=False,
                            slots=1,
                            cc_per_1000=dict(
                                resident=0, ram=1, disk=2, input=3, output=4
                            ),
                        ),
                    )
                ],
            )
        )
    if req.path.startswith("/v1/webui-receipts/"):
        return web.json_response(dict(turns=[]))
    return await model(await req.json())


if not metered:
    app.router.add_route("*", "/v1/{rest:.*}", api)


async def dispatch(req):
    raw = await req.read()
    if not hmac.compare_digest(
        req.headers["X-Chat-Proof"],
        hmac.digest(
            Path("credentials/chat-dispatch").read_bytes(), raw, "sha256"
        ).hex(),
    ):
        raise web.HTTPForbidden()
    obj = json.loads(raw)
    if obj["op"] == "execute":
        return await model(obj["body"])
    return web.json_response({} if obj["op"] == "rates" else [])


async def health(req):
    return web.json_response(dict(status="ok", loaded=True))


async def start(app):
    for endpoint, handler in [("local.sock", dispatch), (19136, health)]:
        server = web.Application()
        server.router.add_route("*", "/{rest:.*}", handler)
        runner = web.AppRunner(server)
        await runner.setup()
        site = (
            web.UnixSite(runner, endpoint)
            if isinstance(endpoint, str)
            else web.TCPSite(runner, "127.0.0.1", endpoint)
        )
        await site.start()


if not metered:
    app.on_startup.append(start)
web.run_app(app, host="127.0.0.1", port=38141, access_log=None)
