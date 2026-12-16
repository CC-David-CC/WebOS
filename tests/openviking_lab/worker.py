"""Local llama.cpp worker for the isolated WebOS inference listener. Synthetic accounts only."""

import hashlib
import hmac
import json
import os
from pathlib import Path
from uuid import uuid4

from aiohttp import ClientSession, web
from webos_inference.metering import PREFIX, sign

if (
    not os.environ.get("PGHOST", "").startswith("/")
    or os.environ.get("WEBOS_TEST_COMPUTE_QUEUE_DATABASE") != "webos_qa_compute_queue01"
):
    raise RuntimeError("Disposable database required")
credentials = Path("credentials")
dispatch = (credentials / "lab-dispatch").read_bytes()
worker = (credentials / "lab-worker").read_bytes()
router = (credentials / "inference-router-key").read_text().strip()
instance = str(uuid4())
llama = "http://127.0.0.1:19135"


async def health(request):
    async with ClientSession() as client, client.get(llama + "/health") as raw:
        return web.json_response({"status": "ok", "loaded": raw.status == 200})


async def complete(request):
    if not hmac.compare_digest(
        request.headers.get("Authorization", ""), "Bearer " + router
    ):
        raise web.HTTPUnauthorized()
    body = await request.json()
    binding = body.pop("prompt_cache_key")
    if not binding.startswith(PREFIX):
        raise web.HTTPForbidden()
    job, limit, signature, inner = binding[len(PREFIX) :].split(".", 3)
    if not hmac.compare_digest(
        signature, sign(dispatch, "run-v2", [job, int(limit), inner])
    ):
        raise web.HTTPForbidden()
    common = {"request": job, "execution": str(uuid4()), "slot": "local-slot"}
    ref = hashlib.sha256(job.encode()).hexdigest()[:12]
    msg = str(body["messages"])
    markers = [s for s in ("PEBBLE-742", "MAPLE-624", "INDIGO-913") if s in msg]
    assert len(markers) <= 1 and msg.count("Quoted evidence") <= 1
    if markers:
        assert msg.count("Quoted evidence") == 1
        assert "The kitchen is yellow" not in msg
    body.pop("metadata", None)
    body.update(
        model="local",
        temperature=0,
        max_tokens=min(int(limit), 256),
        chat_template_kwargs={"enable_thinking": False},
    )
    async with ClientSession() as client:

        async def event(operation, **fields):
            data = dict(common, **fields)
            async with client.post(
                "http://127.0.0.1:19138/internal/inference-meter/" + operation,
                json=data,
                headers={"X-Worker-Signature": sign(worker, operation, data)},
            ) as response:
                response.raise_for_status()
                return await response.json()

        # Upper bound for this isolated small-document scenario. No generation before grant.
        grant = await event("authorize", inputs=2048, outputs=body["max_tokens"])
        if not grant["granted"]:
            print(ref, "denied before inference", flush=True)
            raise web.HTTPPaymentRequired()
        print(
            ref,
            "authorized",
            grant["ceiling_cc"],
            "evidence",
            msg.count("Quoted evidence"),
            flush=True,
        )
        if body.get("stream"):
            body["stream_options"] = {"include_usage": True}
        async with client.post(llama + "/v1/chat/completions", json=body) as response:
            response.raise_for_status()
            raw = await response.read()
            frames = (
                [
                    json.loads(line[6:])
                    for line in raw.splitlines()
                    if line.startswith(b"data: {")
                ]
                if body.get("stream")
                else [json.loads(raw)]
            )
            usage = next(
                frame["usage"] for frame in reversed(frames) if frame.get("usage")
            )
            outcome = next(
                c["finish_reason"]
                for f in frames
                for c in f["choices"]
                if c.get("finish_reason")
            )
            resident = usage.get("prompt_tokens_details", {}).get("cached_tokens", 0)
            counts = {
                "resident": resident,
                "host_ram": 0,
                "local_disk": 0,
                "evaluated": usage["prompt_tokens"] - resident,
                "accepted": usage["completion_tokens"],
                "unknown": 0,
            }
            receipt = {
                "native_instance": instance,
                "native_request": frames[0]["id"],
                "single_leg": True,
                "outcome": outcome,
                "counters": counts,
            }
            await event("receipt", **receipt)
            print(ref, "reported", counts, flush=True)
            return web.Response(
                body=raw,
                content_type=response.content_type,
                headers={"x-litellm-model-id": "local-slot"},
            )


app = web.Application()
app.router.add_get("/health", health)
app.router.add_post("/v1/chat/completions", complete)
web.run_app(app, host="127.0.0.1", port=19136, access_log=None)
