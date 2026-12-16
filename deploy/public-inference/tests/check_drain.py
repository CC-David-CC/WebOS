"""Isolated standalone listener and DB rehearsal. See DRAIN.md for the lab boundary."""
import asyncio
import hmac
import json
import os
from pathlib import Path
import secrets
import tempfile
import time
import uuid
from unittest.mock import patch

import aiohttp
from aiohttp import web
from check_postgres import (Store, SERVICE, InferenceAPI, Local, GateStore, BODY, MODEL,
                            SLOT, SECRET, RESULT, database, setup, operations, query,
                            metering, chatlink, fleet_jobs, cache)
from webos_inference import __main__ as standalone, drain, transfers


class Reply:
    headers = {"x-litellm-model-id": SLOT}
    status = 200

    @property
    def content(self):
        return self

    async def iter_chunked(self, size):
        yield json.dumps(RESULT).encode()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def json(self):
        return dict(RESULT)


class Host(Local):
    key = InferenceAPI.key

    def __init__(self, store, key, meter):
        super().__init__(store, key, meter, uuid.uuid4())
        self.meter_port = 1  # Replaced with an ephemeral listener in start().
        self.group_by_deployment = {SLOT: MODEL}
        self.active_copies = set()
        self.transfer_profiles = {}
        self.cache_ports = {}
        self.fleet_enabled = True
        self.jobs = set()

    async def upstream(self, payload, **kwargs):
        job = uuid.UUID(payload["prompt_cache_key"].split(".")[1])
        assert job not in self.jobs
        self.jobs.add(job)
        for operation in ("authorize", "receipt"):
            data = dict(slot=SLOT, request=str(job), execution=str(job))
            if operation == "authorize":
                data.update(inputs=8, outputs=8)
            else:
                data.update(counters=dict(resident=0, host_ram=0, local_disk=0, evaluated=3,
                                          accepted=1, unknown=0), single_leg=True,
                            native_instance="test", native_request="test", outcome="stop")
            signature = metering.sign(SECRET, operation, data)
            async with self.client.post(self.meter_url + operation, json=data,
                                        headers={"X-Worker-Signature": signature}) as response:
                assert response.status == 200
                assert (await response.json())["granted" if operation == "authorize" else "acknowledged"]
        return Reply(), MODEL


async def start(api):
    with patch.object(standalone, "configured", return_value=api):
        app = standalone.application()
    runner = web.AppRunner(app, access_log=None, shutdown_timeout=920)
    sites = []
    real = web.TCPSite

    def ephemeral(runner, address, port):
        sites.append(real(runner, "127.0.0.1", 0))
        return sites[-1]

    try:
        with patch.object(web, "TCPSite", ephemeral):
            await runner.setup()
        api.meter_url = "http://127.0.0.1:%d/internal/inference-meter/" % sites[0]._runner.addresses[0][1]
        await web.TCPSite(runner, "127.0.0.1", 0).start()
    except BaseException:
        await runner.cleanup()
        raise
    return runner, "http://127.0.0.1:%d/v1/" % runner.addresses[0][1]


async def rehearsal(path, client, private):
    store = Store(SERVICE)
    users = setup(store)
    before = query(store, "SELECT seq FROM webos_ledger.operations WHERE status='held' ORDER BY seq")
    meter = metering.Metering(store.active_tariff(), secrets.token_bytes(32), {SLOT: (MODEL, SECRET)})
    meter.cache_slots = {SLOT}
    signing = secrets.token_bytes(32)
    (path / "chat-dispatch").write_bytes(signing)
    token = store.manage(users[0]["owner"], "create-key", dict(label="offline"))["secret"]
    auth = {"Authorization": "Bearer " + token}
    control = path / "drain.sock"

    async def command(line="status", disconnect=False):
        reader, writer = await asyncio.open_unix_connection(control)
        try:
            writer.write((line + "\n").encode())
            await writer.drain()
            if not disconnect:
                return json.loads(await reader.readline())
        finally:
            writer.close()
            await writer.wait_closed()

    async def transition(action):
        prior = await command()
        change = action + " " + prior["epoch"]
        result = await command(change)
        assert result["paused"] == (action == "drain")
        assert (await command(change)) == dict(error="stale_or_invalid")
        return result

    async def send(kind="public", *, job=None, expected=200, body=None, action="execute"):
        job = str(job or uuid.uuid4())
        if kind == "private":
            raw = json.dumps(dict(op=action, owner=users[1]["owner"], job=job, time=time.time(),
                                  body=BODY, conversation=job)).encode()
            request = private.post("http://localhost/", data=raw, headers={
                "X-Chat-Proof": hmac.digest(signing, raw, "sha256").hex()})
        else:
            headers = dict(auth, **{"Idempotency-Key": job})
            headers["Content-Type"] = "application/json"
            if kind == "fleet":
                parent = uuid.uuid4()
                fleet_jobs.register(store, store.authenticate(token), uuid.UUID(job), parent,
                                    uuid.uuid4(), "gpu", MODEL, dict(mock=True), time.time() + 90)
                headers.update({"X-WebOS-QCodex-Thread": job, "X-WebOS-QCodex-Fork-Parent": str(parent),
                                "X-WebOS-QCodex-Turn": str(uuid.uuid4())})
            url = base + ("chat-cache" if kind == "cache" else "chat/completions")
            request = client.post(url, headers=headers, **({"data": body} if hasattr(body, "__aiter__")
                                                          else {"json": body or BODY}))
        async with request as response:
            raw = await response.read()
            assert response.status == expected, (kind, response.status, expected)
            if expected == 503:
                assert response.headers["Retry-After"] == "5" and b"service_draining" in raw
            elif expected == 200:
                return json.loads(raw)

    def host():
        return Host(store, users[0], meter)

    api = host()
    runner, base = await start(api)
    try:
        assert (await command())["idle"] and control.stat().st_mode & 0o777 == 0o600
        assert (await command("resume"))["error"] == "stale_or_invalid"
        try:
            await start(host())
        except BlockingIOError:
            pass
        else:
            raise AssertionError("second owner")
        assert (await command())["idle"]
        async with client.post(base + "drain", headers=auth) as response:
            assert response.status == 404
        async with client.post(base + "chat/completions", json=BODY) as response:
            assert response.status == 401
        async with private.post("http://localhost/", data=b"{}") as response:
            assert response.status == 401
        print("PASS closed startup, owner exclusion, protected control, authentication")

        t = time.monotonic()
        await asyncio.gather(*(send(kind, expected=503) for kind in ("public", "private") for _ in range(8)))
        print("16 concurrent refusals seconds", round(time.monotonic() - t, 4))
        for action in ("begin-job", "copy-prefix", "clear", "preview", "copy", "quote-copy", "quote-cpu"):
            await send("cache", expected=503, body={"action": action, "thread": str(uuid.uuid4())})
        await send(body=dict(BODY, qcodex_prepare={}), expected=503)
        await send("private", action="receipts")
        await send("private", action="cancel")
        await send("cache", body=dict(action="status", thread=str(uuid.uuid4())))
        assert not api.jobs and (await command())["idle"]
        print("PASS new submissions blocked, status, receipt and cancel accessible")

        for phase in ("before", "after"):
            for kind in ("public", "private", "fleet"):
                await transition("resume")
                gate = GateStore(phase)
                api.store = gate
                existing = asyncio.create_task(send(kind))
                try:
                    assert await asyncio.to_thread(gate.arrived.wait, 2)
                    await transition("drain")
                    state = await command()
                    assert not state["idle"] and state["active"]
                    await send("public", expected=503)
                    await send("private", expected=503)
                finally:
                    gate.go.set()
                await existing
                api.store = store
                assert (await command())["idle"]
                print("PASS admitted", kind, phase, "commit including signed grant and receipt")
        assert len(api.jobs) == 6

        await transition("resume")
        entered, release = asyncio.Event(), asyncio.Event()

        async def partial():
            yield b" "
            entered.set()
            await release.wait()
            yield json.dumps(BODY).encode()

        exchange = asyncio.create_task(send(body=partial(), expected=503))
        await asyncio.wait_for(entered.wait(), 2)
        while not (await command())["active"]:
            await asyncio.sleep(.005)
        epoch = (await command())["epoch"]
        await command("drain " + epoch, disconnect=True)
        while not (await command())["paused"]:
            await asyncio.sleep(.005)
        assert not (await command())["idle"]
        release.set()
        await exchange
        assert len(api.jobs) == 6 and (await command())["idle"]
        print("PASS late body rejected, disconnect after drain stays paused")

        await transition("resume")
        job = uuid.uuid4()
        gate = GateStore("after")
        api.store = gate
        existing = asyncio.create_task(send("private", job=job, expected=409))
        try:
            assert await asyncio.to_thread(gate.arrived.wait, 2)
            await transition("drain")
            assert (await send("private", job=job, action="cancel"))["cancelled"]
        finally:
            gate.go.set()
        await existing
        api.store = store
        assert (await command())["idle"] and len(api.jobs) == 6
        assert (await send("private", job=job, action="receipts"))[0]["status"] == "cancelled"
        print("PASS signed cancellation during drain before dispatch")

        key, job, parent = store.authenticate(token), uuid.uuid4(), uuid.uuid4()
        fleet_jobs.register(store, key, job, parent, uuid.uuid4(), "gpu", MODEL, dict(mock=True), time.time()+90)
        assert (await command())["outstanding"]["waiting_jobs"]
        for action in ("job-status", "cancel-job"):
            await send("cache", body=dict(action=action, thread=str(parent), job=str(job)))
        assert (await command())["idle"]
        print("PASS unclaimed job blocks idle, status and cancellation preserved")

        for action, target, method in (("clear", cache, "manage"), ("copy", transfers, "command"),
                                       ("begin-job", fleet_jobs, "command")):
            entered, release = asyncio.Event(), asyncio.Event()
            calls = []

            async def operation(*args):
                calls.append(action)
                entered.set()
                await release.wait()
                return {"ok": True}

            await transition("resume")
            with patch.object(target, method, operation):
                body = dict(action=action, thread=str(uuid.uuid4()))
                task = asyncio.create_task(send("cache", body=body))
                try:
                    await asyncio.wait_for(entered.wait(), 2)
                    await transition("drain")
                    assert not (await command())["idle"]
                    await send("cache", body=body, expected=503)
                finally:
                    release.set()
                assert (await task)["ok"] and calls == [action]
            assert (await command())["idle"]
            print("PASS controlled", action, "completed once")

        with patch.object(drain, "outstanding", side_effect=drain.InferenceError(503,"offline","offline")):
            status = await command()
            assert not status["idle"] and status["error"] == "database_unavailable"
        epoch = (await command())["epoch"]
    finally:
        await runner.cleanup()
    assert not control.exists()
    for job in api.jobs:
        assert [x["status"] for x in operations(store, job)] == ["released", "posted"]
    t = time.monotonic()
    with patch.object(store, "active_tariff", return_value="invalid"):
        try:
            await start(host())
        except RuntimeError as exc:
            assert "tariff" in str(exc)
        else:
            raise AssertionError("startup should fail")
    api = host()
    runner, base = await start(api)
    try:
        print("failed startup and in-process listener restoration seconds", round(time.monotonic()-t, 4))
        assert (await command())["idle"] and (await command("resume " + epoch))["error"]
        await send("private", expected=503)
        await transition("resume")
        await send("public")
        await send("private")
        await transition("drain")
        assert (await command())["idle"]
    finally:
        await runner.cleanup()
    assert query(store, "SELECT seq FROM webos_ledger.operations WHERE status='held' ORDER BY seq") == before
    print("PASS restored closed, stale resume denied, both transports recover, no new held charges")


async def main():
    with tempfile.TemporaryDirectory() as name:
        path = Path(name)
        chatlink.SOCKET = path / "dispatch.sock"
        os.environ.update(CREDENTIALS_DIRECTORY=name, STATE_DIRECTORY=name,
                          WEBOS_INFERENCE_DRAIN_DIRECTORY=name, WEBOS_INFERENCE_ROLE="standalone")
        async with aiohttp.ClientSession() as client, aiohttp.ClientSession(
                connector=aiohttp.UnixConnector(path=str(chatlink.SOCKET))) as private:
            await asyncio.wait_for(rehearsal(path, client, private), 35)


if __name__ == "__main__":
    with database():
        asyncio.run(main())
