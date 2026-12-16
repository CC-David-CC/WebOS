"""WebOS account API and its OpenAI-compatible inference routes."""

import asyncio
import hashlib
import ipaddress
import json
import os
import re
from contextlib import nullcontext
from functools import wraps
from pathlib import Path

from aiohttp import ClientError, ClientSession, ClientTimeout, DummyCookieJar, web

from .chat_tools import VISION_MODELS, collect_calls, invalid, message_length, normalize_messages, tool_call_ids, tool_options
from .store import InferenceError, Store, unavailable
from . import drain, admission, cache, catalog, continuations, fleet_jobs, meter_listener, metering, placement, tips, transfers


BODY_BYTES = 128 * 1024 * 1024
REPLY_BYTES = 16 * 1024 * 1024
MAX_OUTPUT = 32768
RETRY = re.compile(r"[!-~]{1,128}")
GROUP_ID = re.compile(r"qwen4-[a-z0-9-]+-(?:cpu|gpu)")


def public_client_ip(request):
    """Caddy overwrites X-Forwarded-For on the loopback-only public API hop."""
    forwarded = request.headers.getall("X-Forwarded-For", [])
    if request.remote not in ("127.0.0.1", "::1") or len(forwarded) != 1 or "%" in forwarded[0]:
        return None
    try:
        address = ipaddress.ip_address(forwarded[0])
    except ValueError:
        return None
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    return str(address)


REQUEST_FIELDS = {
    "tools", "tool_choice", "parallel_tool_calls", "prompt_cache_key",
    "model", "messages", "n", "stream", "stream_options", "temperature", "top_p",
    "presence_penalty", "frequency_penalty", "max_tokens", "max_completion_tokens", "stop", "seed",
}
QWEN_CONTROLS = {"reasoning_effort", "preserve_thinking", "enable_thinking"}
QWEN_FIELDS = QWEN_CONTROLS | {"chat_template_kwargs", "top_k", "min_p", "repetition_penalty"}


def qwen_parameters(body):
    template = body.get("chat_template_kwargs", {})
    if not isinstance(template, dict) or template.keys() - QWEN_CONTROLS:
        raise invalid("Unsupported Qwen chat template options.")
    controls = dict(template)
    for key in QWEN_CONTROLS:
        if key in body:
            if key in controls and (type(controls[key]) is not type(body[key]) or controls[key] != body[key]):
                raise invalid(f"Conflicting values for {key}.")
            controls[key] = body[key]
    for key in ("enable_thinking", "preserve_thinking"):
        if key in controls and type(controls[key]) is not bool:
            raise invalid(f"{key} must be a boolean.")
    effort = controls.get("reasoning_effort", "high" if controls.get("enable_thinking") else "off")
    if effort == "none":
        effort = "off"
    if effort not in ("off", "low", "high", "xhigh"):
        raise invalid("reasoning_effort must be off, low, high or xhigh.")
    enabled = effort != "off"
    if controls.get("enable_thinking", enabled) != enabled:
        raise invalid("enable_thinking conflicts with reasoning_effort.")
    top_k = body.get("top_k", 20)
    min_p = body.get("min_p", 0.0)
    repeat = body.get("repetition_penalty", 1.0)
    if type(top_k) is not int or not 1 <= top_k <= 64:
        raise invalid("top_k must be an integer from 1 to 64.")
    if type(min_p) not in (float, int) or not 0 <= min_p <= 1:
        raise invalid("min_p must be between 0 and 1.")
    if type(repeat) not in (float, int) or not 0 < repeat < float("inf"):
        raise invalid("repetition_penalty must be a positive finite number.")
    return {
        "chat_template_kwargs": {"reasoning_effort": effort, "enable_thinking": enabled,
                                 "preserve_thinking": controls.get("preserve_thinking", True)},
        "temperature": body.get("temperature", 1.0 if enabled else 0.7),
        "top_p": body.get("top_p", 0.95 if enabled else 0.80),
        "presence_penalty": body.get("presence_penalty", 0.0 if enabled else 1.5),
        "top_k": top_k, "min_p": min_p, "repeat_penalty": repeat,
    }


def normalize(body, worker_groups):
    if not isinstance(body, dict):
        raise invalid("Unsupported chat completion parameters.")
    if not isinstance(body.get("model"), str) or body["model"] not in worker_groups:
        raise InferenceError(404, "model_not_found", "Unknown model. Use GET /v1/models.")
    qwen = body["model"].startswith("qwen4-")
    if body.keys() - REQUEST_FIELDS - (QWEN_FIELDS if qwen else set()):
        raise invalid("Unsupported chat completion parameters.")
    tool_options(body)
    vision = VISION_MODELS
    if isinstance(worker_groups,dict):
        vision = tuple(name for name,group in worker_groups.items()
                       if name.endswith("-gpu") and not group.get("maintenance")
                       and group.get("vision", name in VISION_MODELS))
    messages = normalize_messages(body.get("messages"), qwen, body["model"], vision)
    if type(body.get("n", 1)) is not int or body.get("n", 1) != 1:
        raise invalid("Only one completion per request is supported.")
    stream = body.get("stream", False)
    options = body.get("stream_options", {})
    if (type(stream) is not bool or not isinstance(options, dict)
            or options.keys() - {"include_usage"} or type(options.get("include_usage", False)) is not bool
            or ("stream_options" in body and not stream)):
        raise invalid("Invalid stream options.")
    for name, low, high in (("temperature", 0, 2), ("top_p", 0, 1), ("presence_penalty", -2, 2),
                            ("frequency_penalty", -2, 2)):
        if name in body and (type(body[name]) not in (float, int) or not low <= body[name] <= high):
            raise invalid(f"Invalid {name}.")
    if "max_tokens" in body and "max_completion_tokens" in body:
        raise invalid("Specify one output token limit.")
    for key in ("max_tokens", "max_completion_tokens"):
        if key in body and (type(body[key]) is not int or not 1 <= body[key] <= MAX_OUTPUT):
            raise invalid(f"Output token limit must be between 1 and {MAX_OUTPUT}.")
    if "seed" in body and (type(body["seed"]) is not int or not -(2**31) <= body["seed"] < 2**31):
        raise invalid("Invalid seed.")
    if "stop" in body:
        stops = [body["stop"]] if isinstance(body["stop"], str) else body["stop"]
        if not isinstance(stops, list) or not 1 <= len(stops) <= 4 or any(
                not isinstance(stop, str) or not 1 <= len(stop) <= 128 or "\x00" in stop for stop in stops):
            raise invalid("Invalid stop sequence.")
    upstream = {key: value for key, value in body.items()
                if key in REQUEST_FIELDS and key not in ("stream_options", "max_completion_tokens")}
    if qwen:
        upstream.update(qwen_parameters(body))
    upstream["messages"] = messages
    if "max_completion_tokens" in body:
        upstream["max_tokens"] = body["max_completion_tokens"]
    if stream:
        upstream["stream_options"] = {"include_usage": True}
    return upstream, options.get("include_usage", False)


def usage(response):
    data = response.get("usage")
    if not isinstance(data, dict):
        return None, None

    def count(name):
        value = data.get(name)
        return value if type(value) is int and 0 <= value < 2**31 else None

    return count("prompt_tokens"), count("completion_tokens")


def backend_error():
    return InferenceError(503, "worker_unavailable", "The requested inference worker is unavailable.")


def sse(data):
    return b"data: " + json.dumps(data, ensure_ascii=True, separators=(",", ":")).encode() + b"\n\n"


def error_body(error):
    return {"error": {"message": str(error), "type": error.code, "code": error.code}}


def api_error(handler):
    @wraps(handler)
    async def handle(self, request):
        try:
            return await handler(self, request)
        except InferenceError as error:
            headers = {"Cache-Control": "no-store"}
            if error.code == "service_draining":
                headers.update(drain.RETRY)
            if error.status == 429:
                headers["Retry-After"] = "2"
            if error.status == 401:
                headers["WWW-Authenticate"] = "Bearer"
            return web.json_response(error_body(error), status=error.status, headers=headers)

    return handle


class InferenceAPI:
    def __init__(self, store, url, credential, worker_groups, *, meter=None,
                 metered_models=(), meter_port=None):
        if not isinstance(worker_groups, dict) or not worker_groups:
            raise ValueError("A worker group manifest is required")
        if not credential or any(c.isspace() for c in credential):
            raise ValueError("Invalid private inference credential")
        self.store = store
        self.url = url.rstrip("/") + "/chat/completions"
        self.credential = credential
        self.worker_groups = worker_groups
        members = set()
        for name, group in self.worker_groups.items():
            if type(group.get("maintenance", False)) is not bool:
                raise ValueError(f"Invalid maintenance flag for {name}")
            ids = group["deployments"]
            if (not GROUP_ID.fullmatch(name) or len(name) > 80
                    or not isinstance(ids, list) or not ids or any(not isinstance(i, str) or not i for i in ids)
                    or members.intersection(ids) or len(ids) != len(set(ids))):
                raise ValueError(f"Invalid worker group {name}")
            members.update(ids)
        self.group_by_deployment = {slot: name for name, group in self.worker_groups.items()
                                    for slot in group["deployments"]}
        self.meter = meter
        self.metered_models = frozenset(metered_models)
        self.meter_port = meter_port
        if self.metered_models:
            if not meter or not self.metered_models.issubset(self.worker_groups):
                raise ValueError("Unknown metered model")
            for model in self.metered_models:
                if any(meter.slots.get(slot, (None, None))[0] != model
                       for slot in self.worker_groups[model]["deployments"]):
                    raise ValueError(f"Missing worker meter for {model}")
        self.cache_ports = {}
        for group in worker_groups.values():
            if "cache_port" in group or "cache_ports" in group:
                ports = [group["cache_port"]] if "cache_port" in group else group["cache_ports"]
                if not isinstance(ports, list) or len(ports) != len(group["deployments"]):
                    raise ValueError("Invalid cache control ports")
                for slot, port in zip(group["deployments"], ports):
                    if type(port) is not int or not 1 <= port <= 65535 or port in self.cache_ports.values():
                        raise ValueError("Invalid cache control port")
                    if not meter or slot not in meter.slots:
                        raise ValueError("A cache worker requires metering")
                    self.cache_ports[slot] = port
        continuations.configure(self)
        transfers.configure(self)
        self.fleet_enabled = os.getenv("WEBOS_INFERENCE_FLEET_JOBS") == "1"
        self.fleet_tasks = {}
        if meter:
            meter.cache_slots = frozenset(self.cache_ports)
        self.pending = set()
        self.tip_locks = tips.queues(self.worker_groups)
        self.tip_waiters = {}

    @classmethod
    def configured(cls, store):
        directory = Path(os.environ["CREDENTIALS_DIRECTORY"])
        manifest = os.environ.get("WEBOS_INFERENCE_WORKER_GROUPS")
        groups = json.loads(Path(manifest).read_text()) if manifest else {}
        meter_file = os.environ.get("WEBOS_INFERENCE_METER_MANIFEST")
        meter, models = meter_listener.load(meter_file, directory) if meter_file else (None, ())
        return cls(store, os.environ["WEBOS_INFERENCE_UPSTREAM"],
                   (directory / "inference-router-key").read_text().strip(),
                   groups, meter=meter,
                   metered_models=models, meter_port=int(os.environ["WEBOS_INFERENCE_METER_PORT"]) if meter else None)

    async def lifecycle(self, app):
        version = await asyncio.to_thread(self.store.active_tariff)
        if version is not None and (not self.worker_groups or not self.meter or self.meter.tariff != version
                                    or self.metered_models != set(self.worker_groups)):
            raise RuntimeError("The active public tariff requires metering on every named group")
        while await asyncio.to_thread(self.store.recover, startup=True):
            pass
        async with ClientSession(timeout=ClientTimeout(total=900, connect=5, sock_read=300),
                                 cookie_jar=DummyCookieJar(), read_bufsize=256 * 1024) as self.client:
            control = None
            if self.meter and self.meter_port:
                listener = meter_listener.application(self.meter,self.store)
                drain.observe(self, listener)
                control = web.AppRunner(listener)
                await control.setup()
                await web.TCPSite(control, "127.0.0.1", self.meter_port).start()
            reconciliation = asyncio.create_task(self.reconcile())
            try:
                yield
            finally:
                reconciliation.cancel()
                await admission.drain(reconciliation, *tuple(self.pending))
                if control is not None:
                    await control.cleanup()

    async def reconcile(self):
        while True:
            await asyncio.sleep(15)
            try:
                gate = getattr(self, "drain_gate", None)
                with gate.work() if gate else nullcontext():
                    await asyncio.to_thread(self.store.recover)
                    await transfers.recover(self)
            except InferenceError:
                continue

    async def key(self, request):
        headers = request.headers.getall("Authorization", [])
        token = headers[0][7:] if len(headers) == 1 and headers[0][:7].lower() == "bearer " else ""
        return await asyncio.to_thread(self.store.authenticate, token)

    def require_enabled(self, name):
        if self.worker_groups[name].get("maintenance"):
            raise InferenceError(503, "worker_maintenance", "This worker group is offline for maintenance.")

    @api_error
    async def models(self, request):
        key = await self.key(request)
        rates = await asyncio.to_thread(catalog.prices, self.store, self.meter.tariff) if self.meter else {}
        entries = [catalog.describe(self, key, name, group, rates)
                   for name, group in self.worker_groups.items()]
        return web.json_response({"object": "list", "data": entries}, headers={"Cache-Control": "no-store"})

    @api_error
    async def worker_placement(self, request):
        key = await self.key(request)
        thread = placement.uuid_value(request.query.get("thread"))
        if not thread:
            raise invalid("Provide the QCodex thread ID.")
        turn = placement.uuid_value(request.query.get("turn"))
        row = await asyncio.to_thread(placement.last_completed, self.store, key["owner"], thread, turn)
        host = row["worker_group"].rsplit("-", 1)[0]
        for processor in ("cpu", "gpu"):
            target = f"{host}-{processor}"
            group = self.worker_groups.get(target)
            row[processor] = target if group and not group.get("maintenance") else None
        return web.json_response(row, headers={"Cache-Control": "no-store"})

    @api_error
    async def chat_cache(self, request):
        key = await self.key(request)
        if request.content_type != "application/json" or request.headers.get("Content-Encoding") or not (
                0 < (request.content_length or 0) <= 1024):
            raise invalid("Provide a small JSON cache request.")
        try:
            data = await request.json()
        except (ValueError, UnicodeError, RecursionError):
            raise invalid("Invalid cache request.") from None
        if not isinstance(data, dict) or data.get("action") not in (
                "status", "jobs", "job-status", "copy-status", "cancel-job"):
            drain.require_open(self)
        if isinstance(data, dict) and data.get("action") in ("begin-job","cancel-job","jobs","job-status","copy-prefix"):
            if not self.fleet_enabled:
                raise invalid("Worker jobs are disabled.")
            result = await fleet_jobs.command(self, key, data)
            return web.json_response(result, headers={"Cache-Control":"no-store"})
        if isinstance(data, dict) and data.get("action") in ("copy", "quote-copy", "copy-status"):
            thread = placement.uuid_value(data.get("thread"))
            if not thread:
                raise invalid("Provide the source thread.")
            row = await transfers.command(self, key, thread, data)
            return web.json_response(row, headers={"Cache-Control": "no-store"})
        if not isinstance(data, dict) or data.keys() - {"thread", "action", "confirm", "target"}:
            raise invalid("Unknown cache request field.")
        thread = placement.uuid_value(data.get("thread"))
        if not thread or not isinstance(data.get("confirm", ""), str):
            raise invalid("Provide the thread ID and a valid cache operation.")
        if data.get("action") == "quote-cpu":
            if "target" in data:
                transfers.group(self, data["target"])
            row, _, _ = await continuations.quote(self, key["owner"], thread, target=data.get("target"))
            return web.json_response(row, headers={"Cache-Control": "no-store"})
        if "target" in data:
            raise invalid("A destination requires a CPU quote.")
        busy = self.fleet_enabled and await asyncio.to_thread(fleet_jobs.busy,self.store,key["owner"],thread)
        if busy and data.get("action") != "status":
            raise transfers.conflict("A job still needs this turn. Check /jobs.")
        row = await cache.manage(self, key["owner"], thread, data.get("action"), data.get("confirm", ""))
        if busy:
            row["busy"] = True
        return web.json_response(row, headers={"Cache-Control": "no-store"})

    @api_error
    async def goal_usage(self, request):
        key = await self.key(request)
        goal, thread, turn = (placement.uuid_value(request.query.get(k)) for k in ("goal","thread","turn"))
        if (goal is not None and (thread or turn)) or (goal is None and not (thread and turn)):
            raise invalid("Provide the goal ID, or the thread and turn IDs.")
        scope = request.query.get("scope", "goal")
        if scope == "turn" and thread and turn:
            row = await asyncio.to_thread(metering.turn_usage, self.store, key["owner"], thread, turn)
        elif scope == "goal":
            row = await asyncio.to_thread(metering.goal_usage, self.store, key["owner"], goal, thread, turn)
        else:
            raise invalid("Use scope=turn with a thread and turn, or scope=goal.")
        return web.json_response(row,headers={"Cache-Control":"no-store"})

    @api_error
    async def chat(self, request):
        key = await self.key(request)
        drain.require_open(self)
        if request.content_type != "application/json" or request.headers.get("Content-Encoding"):
            raise invalid("Provide an uncompressed JSON request.")
        too_large = InferenceError(413, "request_too_large", f"The JSON body exceeds {BODY_BYTES // (1024 * 1024)} MiB.")
        if request.content_length is not None and request.content_length > BODY_BYTES:
            raise too_large
        raw = bytearray()
        async for part in request.content.iter_chunked(65536):
            if len(raw) + len(part) > BODY_BYTES:
                raise too_large
            raw.extend(part)
        try:
            body = json.loads(raw.decode("utf-8"))
            del raw
            prepare = isinstance(body, dict) and "qcodex_prepare" in body
            client_ceiling = metering.request_ceiling(body, self.metered_models)
            upstream, include_usage = await asyncio.to_thread(
                normalize, {k:v for k,v in body.items() if k not in ("qcodex_prepare","webos_max_cc")} if prepare or client_ceiling is not None else body,
                self.worker_groups)
            preparation = body.get("qcodex_prepare") if prepare else None
            self.require_enabled(upstream["model"])
            fingerprint = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).digest()
            del body
        except (ValueError, RecursionError):
            raise invalid("Invalid JSON chat completion.") from None
        # Partial uploads that predate a pause have not been admitted.
        drain.require_open(self)
        retries = request.headers.getall("Idempotency-Key", [])
        if retries and (len(retries) != 1 or not RETRY.fullmatch(retries[0])):
            raise invalid("Invalid Idempotency-Key.")
        thread = placement.uuid_value(request.headers.get("X-WebOS-QCodex-Thread"))
        turn = placement.uuid_value(request.headers.get("X-WebOS-QCodex-Turn"))
        goal = placement.uuid_value(request.headers.get("X-WebOS-QCodex-Goal"))
        fork_parent = placement.uuid_value(request.headers.get("X-WebOS-QCodex-Fork-Parent"))
        if turn and not thread:
            raise invalid("A QCodex turn requires a thread.")
        if goal and not (thread and turn):
            raise invalid("A QCodex goal reference requires its thread and turn.")
        if fork_parent and (not thread or not turn or fork_parent == thread):
            raise invalid("A QCodex fork requires its parent, a distinct child thread and the child's turn.")
        messages = upstream["messages"]
        if str(upstream.get("prompt_cache_key", "")).startswith((tips.PREFIX,"pcc-meter-v1.",metering.PREFIX,"pcc-read-v1.")):
            raise invalid("That cache key namespace is reserved.")
        job = await fleet_jobs.binding(self,key,thread,fork_parent,upstream,prepare,turn)
        if job:
            fleet_jobs.collect_reply(job,upstream)
        tip = await asyncio.to_thread(tips.saved_tip, upstream, key["owner"], self.tip_locks, fork_parent=fork_parent, thread=thread)
        if prepare:
            if "cpu_ports" not in self.worker_groups[upstream["model"]] or not fork_parent or tip:
                raise invalid("CPU preparation requires a separate metered child of a GPU conversation.")
            await continuations.prepare_terminal(self, key["owner"], fork_parent, upstream, preparation,job)
        elif "cpu_ports" in self.worker_groups[upstream["model"]] or (job and (job["snapshot"] or {}).get("gpu")):
            await continuations.prepare(self, key["owner"], thread, fork_parent, tip, upstream,job)
        elif tip:
            upstream["prompt_cache_key"] = tip[1]
        order = None
        if upstream["model"] in self.metered_models:
            outputs = upstream.setdefault("max_tokens", MAX_OUTPUT)
            eligible = [upstream["model"]]
            order = (self.meter.tariff,eligible,outputs,thread,turn,goal)
            if client_ceiling is not None:
                order += (client_ceiling,)
        # The owner is registered before it can create a row. Cancellation
        # before its first instruction therefore has nothing to reconcile.
        ident = (key["id"], thread) if job else None
        if job and ident in self.fleet_tasks:
            raise fleet_jobs.conflict()
        dispatched = False

        async def serve():
            nonlocal dispatched
            row, cancelled = await admission.joined(
                self.store.admit, key, upstream["model"], messages,
                sum(message_length(m) for m in messages),
                "fleet-"+str(thread) if job else retries[0] if retries else None,
                fingerprint, public_client_ip(request), **({"meter_order":order} if order else {}),
                **({"fleet_job":thread} if job else {}))
            if row["replay"] or row["status"] == "insufficient_cc":
                if cancelled is not None:
                    raise cancelled
                if row["status"] == "insufficient_cc":
                    if order:
                        raise InferenceError(402,"insufficient_cc","Available credit does not cover the requested token limit.")
                    raise InferenceError(402, "insufficient_cc", "A completion requires 1 CC.")
                return await self.replay(request, row, upstream.get("stream"), include_usage)
            try:
                if cancelled is not None:
                    raise cancelled
                if not job and (request.transport is None or request.transport.is_closing()):
                    raise ConnectionResetError()
                if order:
                    upstream["prompt_cache_key"] = self.meter.binding(row["id"],order[2],upstream.get("prompt_cache_key",""))
                row["codex_thread"], row["codex_turn"] = thread, turn
                if tip:
                    row["tip_id"] = tip[0]
                dispatched = True
                if job:
                    return await fleet_jobs.run(self,request,key,job,row,upstream,include_usage)
                return await self.watch_client(request, row, upstream, include_usage)
            except BaseException as error:
                if not dispatched:
                    terminal = "cancelled" if isinstance(error, (asyncio.CancelledError, ConnectionResetError)) else "failed"
                    await admission.finish(self.store, row, terminal)
                raise
            finally:
                if job and not dispatched:
                    await fleet_jobs.release(self, key, thread, job["snapshot"])

        def retired(task):
            self.pending.discard(task)
            if job and self.fleet_tasks.get(ident) is task:
                self.fleet_tasks.pop(ident)

        task = asyncio.create_task(serve())
        if job:
            self.fleet_tasks[ident] = task
        self.pending.add(task)
        task.add_done_callback(retired)
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            if not dispatched and not task.done():
                task.cancel()
                try:
                    await admission.drain(task)
                finally:
                    # Keep the authoritative database failure if cancellation
                    # raced with rollback, rather than signalling a safe retry.
                    if not task.cancelled():
                        task.result()
            if job and task.cancelled():
                raise fleet_jobs.conflict() from None
            raise

    async def watch_client(self, request, row, payload, include_usage):
        # Run generate inline. A new task cancelled before entering its
        # try/finally would otherwise leave the admitted row ownerless.
        owner = asyncio.current_task()

        async def monitor():
            while True:
                await asyncio.sleep(0.2)
                transport = request.transport
                if transport is None or transport.is_closing():
                    owner.cancel()
                    return

        monitor_task = asyncio.create_task(monitor())
        try:
            return await self.generate(request, row, payload, include_usage)
        finally:
            monitor_task.cancel()
            await admission.drain(monitor_task)

    @staticmethod
    def headers(row):
        headers = {"X-Request-ID": str(row["id"]), "Cache-Control": "no-store"}
        if row.get("worker_group"):
            headers["X-WebOS-Worker-Group"] = row["worker_group"]
        return headers

    async def replay(self, request, row, streaming, include_usage):
        if row["status"] != "completed":
            raise InferenceError(409, "request_" + row["status"], "This request ID has already been accepted.")
        result = row["response"]
        if result is None:
            raise InferenceError(410, "transcript_deleted", "The saved response was deleted.")
        if not streaming:
            return web.json_response(result, headers=self.headers(row))
        stream = web.StreamResponse(headers={**self.headers(row), "Content-Type": "text/event-stream"})
        await stream.prepare(request)
        base = {name: result[name] for name in ("id", "created", "model")}
        base["object"] = "chat.completion.chunk"
        choice = result["choices"][0]
        message = dict(choice["message"])
        if "tool_calls" in message:
            message["tool_calls"] = [dict(call, index=i) for i, call in enumerate(message["tool_calls"])]
        reasoning = message.pop("reasoning_content", None)
        if reasoning:
            await stream.write(sse({**base, "choices": [{"index": 0, "delta": {
                "role": "assistant", "reasoning_content": reasoning}, "finish_reason": None}]}))
        await stream.write(sse({**base, "choices": [{"index": 0,
            "delta": message, "finish_reason": None}]}))
        await stream.write(sse({**base, "choices": [{"index": 0,
            "delta": {}, "finish_reason": choice["finish_reason"]}]}))
        if include_usage and "usage" in result:
            await stream.write(sse({**base, "choices": [], "usage": result["usage"]}))
        await stream.write(b"data: [DONE]\n\n")
        return stream

    async def generate(self, request, row, payload, include_usage):
        downstream = None
        completed = False
        lock = None
        tier = payload["model"]
        waiter = None
        try:
            side = tips.is_side_conversation(payload["messages"])
            if "tip_id" in row or (side and tier in self.tip_locks):
                waiter = {"owner": row["owner"], "tip": row.get("tip_id"), "tier": tier, "state": "waiting",
                          "thread": row.get("codex_thread"), "turn": row.get("codex_turn")}
                self.tip_waiters[row["id"]] = waiter
                queue = self.tip_locks[tier]
                await queue.acquire()
                lock = queue
            reply, served = await self.upstream(payload, pinned=waiter is not None or side)
            if waiter is not None:
                waiter["state"] = "generating"
            async with reply:
                header = "x-pcc-slot" if "cpu_ports" in self.worker_groups[tier] else "x-litellm-model-id"
                worker = reply.headers.get(header)
                group = self.group_by_deployment.get(worker)
                if group:
                    await asyncio.to_thread(placement.record, self.store, row, group, worker,
                                            row.get("codex_thread"), row.get("codex_turn"))
                    row["worker_group"] = group
                if payload.get("stream"):
                    if reply.content_type != "text/event-stream":
                        raise backend_error()
                    downstream = web.StreamResponse(headers={
                        **self.headers(row), "Content-Type": "text/event-stream"})
                    await downstream.prepare(request)
                    result = await self.read_stream(reply, downstream, served, include_usage)
                else:
                    raw = bytearray()
                    async for part in reply.content.iter_chunked(65536):
                        if not row.get("_fleet") and (request.transport is None or request.transport.is_closing()):
                            raise ConnectionResetError()
                        raw.extend(part)
                        if len(raw) > REPLY_BYTES:
                            raise backend_error()
                    result = json.loads(raw)
                    result["model"] = served
                choice = result["choices"][0]
                message = choice["message"]
                reasoning = message.get("reasoning_content")
                if reasoning is None:
                    reasoning = ""
                if not isinstance(reasoning, str) or "\x00" in reasoning:
                    raise backend_error()
                calls = message.get("tool_calls")
                if calls is not None:
                    try:
                        tool_call_ids(calls)
                    except InferenceError:
                        raise backend_error() from None
                if choice["finish_reason"] == "tool_calls" and not calls:
                    raise backend_error()
                if (reasoning or calls) and message.get("content") is None:
                    message["content"] = ""
                content = message["content"]
                if (len(result["choices"]) != 1 or message["role"] != "assistant"
                        or not isinstance(content, str) or "\x00" in content or not choice["finish_reason"]):
                    raise backend_error()
                content.encode("utf-8")
                reasoning.encode("utf-8")
            _, cancelled = await admission.joined(self.persist, row, result, message_length(message))
            completed = True
            if cancelled is not None:
                raise cancelled
            if downstream:
                await downstream.write(b"data: [DONE]\n\n")
                return downstream
            return web.json_response(result, headers=self.headers(row))
        except (ConnectionResetError, asyncio.CancelledError):
            if not completed:
                await admission.finish(self.store, row, "cancelled")
            if downstream:
                return downstream
            raise
        except (InferenceError, ClientError, TimeoutError, ValueError, TypeError, KeyError, IndexError) as exc:
            error = exc if isinstance(exc, InferenceError) else backend_error()
            try:
                if not completed:
                    await admission.finish(self.store, row, "tier_busy" if error.status == 429 else "failed")
            except InferenceError:
                error = unavailable()
            if downstream:
                await downstream.write(sse(error_body(error)))
                return downstream
            headers = self.headers(row)
            if error.status == 429:
                headers["Retry-After"] = "2"
            return web.json_response(error_body(error), status=error.status, headers=headers)
        except Exception:
            if not completed:
                await admission.finish(self.store, row, "failed")
            raise
        finally:
            self.tip_waiters.pop(row["id"], None)
            if lock is not None:
                lock.release()

    def persist(self, row, result, length):
        self.store.save_reply(row, result, length, usage(result))
        self.store.finish(row, "completed")

    async def upstream(self, payload, *, pinned=False):
        requested = payload["model"]
        group = self.worker_groups.get(requested)
        if not group:
            raise InferenceError(404, "model_not_found", "Unknown model. Use GET /v1/models.")
        self.require_enabled(requested)
        if not pinned and self.tip_locks[requested].locked():
            raise InferenceError(429, "tier_busy", "The selected host and processor group is busy.")
        body = {**payload, "metadata": {"tags": ["&" + requested]}}
        while True:
            # A cold CPU can spend several minutes in prefill before the
            # router has a first chunk to forward. Keep the request deadline
            # and client-disconnect watcher in force throughout that wait.
            timeout = {}
            if requested.endswith("-cpu") or requested == "qwen4-r730-gpu":
                timeout["timeout"] = ClientTimeout(total=900, connect=5, sock_read=895)
            if "gpu" in payload.get("pcc_branch", {}):
                from . import prefix
                response = await prefix.dispatch(self, payload)
                break
            if "cpu_ports" in group:
                response = await continuations.dispatch(self, group, payload, timeout)
                break
            response = await self.client.post(
                self.url, json=body,
                headers={"Authorization": "Bearer " + self.credential}, allow_redirects=False, **timeout,
            )
            if response.status != 429 or not pinned:
                break
            response.close()
            await asyncio.sleep(1)
        if response.status == 200:
            header = "x-pcc-slot" if "cpu_ports" in group else "x-litellm-model-id"
            if response.headers.get(header) not in group["deployments"]:
                response.close()
                raise backend_error()
            return response, requested
        status = response.status
        response.close()
        if status == 429:
            raise InferenceError(429, "tier_busy", "The selected host and processor group is busy.")
        if status == 402 and requested in self.metered_models:
            raise InferenceError(402,"insufficient_cc","Available credit does not cover the requested token limit.")
        if status in (400, 413, 422):
            raise invalid("The model rejected the input or output limits.")
        raise backend_error()

    @staticmethod
    async def read_stream(reply, downstream, model, include_usage):
        parts = {"content": [], "reasoning_content": []}
        calls = {}
        finish = None
        stats = None
        size = 0
        base = {}
        async for line in reply.content:
            size += len(line)
            if size > REPLY_BYTES:
                raise backend_error()
            if not line.startswith(b"data:"):
                continue
            data = line[5:].strip()
            if data == b"[DONE]":
                if finish is None or not base:
                    raise backend_error()
                message = {"role": "assistant", "content": "".join(parts["content"])}
                if calls:
                    if sorted(calls) != list(range(len(calls))):
                        raise backend_error()
                    message["tool_calls"] = [calls[i] for i in range(len(calls))]
                    for call in message["tool_calls"]:
                        fn = call["function"]
                        fn["arguments"] = "".join(fn["arguments"])
                if parts["reasoning_content"]:
                    message["reasoning_content"] = "".join(parts["reasoning_content"])
                final = {"message": message,
                         "finish_reason": finish, "index": 0}
                result = {**base, "object": "chat.completion", "choices": [final]}
                if stats is not None:
                    result["usage"] = stats
                return result
            event = json.loads(data)
            if "error" in event:
                raise backend_error()
            event["model"] = model
            if not base:
                base = {name: event[name] for name in ("id", "created", "model")}
            choices = event.get("choices", [])
            if len(choices) > 1:
                raise backend_error()
            if choices:
                choice = choices[0]
                delta = choice.get("delta") or {}
                if delta.get("tool_calls") is not None:
                    collect_calls(calls, delta["tool_calls"])
                for field, chunks in parts.items():
                    part = delta.get(field)
                    if part is not None:
                        if not isinstance(part, str):
                            raise backend_error()
                        chunks.append(part)
                finish = choice.get("finish_reason") or finish
            if isinstance(event.get("usage"), dict):
                stats = event["usage"]
            if not include_usage:
                event.pop("usage", None)
            if choices or include_usage:
                await downstream.write(sse(event))
        raise backend_error()

    @api_error
    async def tip_queue(self, request):
        key = await self.key(request)
        own = []
        for job, item in self.tip_waiters.items():
            if item["owner"] == key["owner"]:
                row = {"request": str(job), "tip": item["tip"], "tier": item["tier"], "state": item["state"]}
                for field in ("thread", "turn"):
                    if item.get(field):
                        row[field] = str(item[field])
                own.append(row)
        return web.json_response({"requests": own}, headers={"Cache-Control": "no-store"})

    def register(self, app):
        app.cleanup_ctx.append(self.lifecycle)
        app.router.add_get("/v1/models", self.models, allow_head=False)
        app.router.add_post("/v1/chat/completions", self.chat)
        app.router.add_get("/v1/tip-queue", self.tip_queue)
        if self.worker_groups:
            app.router.add_get("/v1/worker-placement", self.worker_placement, allow_head=False)
        if self.meter:
            app.router.add_post("/v1/chat-cache", self.chat_cache)
            app.router.add_get("/v1/goal-usage",self.goal_usage,allow_head=False)


class AccountManagement:
    """The desktop still manages account keys and history when inference runs separately."""

    def __init__(self, store):
        self.store = store

    def register(self, app):
        # The standalone process owns all /v1 routes, recovery and the meter listener.
        pass


def configured():
    service = os.environ.get("WEBOS_INFERENCE_PGSERVICE")
    if os.environ.get("WEBOS_INFERENCE_ROLE") == "management":
        if not service:
            raise RuntimeError("Account management requires its inference database")
        return AccountManagement(Store(service))
    return InferenceAPI.configured(Store(service)) if service else None
