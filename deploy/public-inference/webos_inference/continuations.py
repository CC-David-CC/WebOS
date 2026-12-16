"""Route explicit CPU continuations to metered readers on the GPU's own host."""

import asyncio
import hashlib
import hmac
import re

from aiohttp import ClientError, ClientTimeout

from . import cache, metering, transfers
from .store import InferenceError
from .placement import uuid_value


def configure(api):
    api.cpu_ports = {}
    api.cpu_busy = set()
    api.cpu_parents = {}
    for name, group in api.worker_groups.items():
        ports = group.get("cpu_ports")
        if ports is None:
            continue
        source = api.worker_groups.get(name[:-3] + "gpu", {})
        if (not name.endswith("-cpu") or name not in api.metered_models
                or not source or not set(source["deployments"]) <= set(api.cache_ports)
                or not isinstance(ports, list) or len(ports) != len(group["deployments"])
                or any(type(p) is not int or not 1 <= p <= 65535 for p in ports)
                or len(set(ports)) != len(ports)
                or set(ports).intersection([*api.cache_ports.values(), *api.cpu_ports.values()])):
            raise ValueError("Invalid local PCC continuation group")
        api.cpu_ports.update(zip(group["deployments"], ports))
        api.cpu_parents.update(dict.fromkeys(group["deployments"]))


# Only a side boundary carrying this explicit, versioned request can opt in.
BRANCH = "\n\nQCodex read-only branch v1 "
BRANCH_LIMIT = 1280 - 128 - 1  # Leave space for a question and its output budget.
PREPARE = re.compile(r"prepare ([0-9a-f]{64}) ([1-9][0-9]{0,6})")


def branch_source(store, owner, parent, turn, model, allow_copies=False):
    """For an explicit CPU follow-up, find one unambiguous GPU root for this account."""
    with store.transaction() as db:
        prior = db.execute("""
            SELECT worker_group FROM request
            WHERE owner=%s AND codex_thread=%s AND status='completed'
            ORDER BY started_at DESC, id DESC LIMIT 1
        """, (owner, parent)).fetchone()
        if not prior or prior["worker_group"] != model:
            return parent
        roots = db.execute("""
            SELECT DISTINCT codex_thread FROM request
            WHERE owner=%s AND codex_turn=%s AND worker_group=%s AND status='completed'
              AND codex_thread IS NOT NULL LIMIT 2
        """, (owner, turn, model[:-3] + "gpu")).fetchall()
        if allow_copies and not roots:
            roots = db.execute("""
                SELECT DISTINCT r.thread AS codex_thread FROM checkpoint_route r
                  JOIN checkpoint_move m USING(job)
                WHERE m.owner=%s AND r.turn=%s AND m.target_host=%s
                  AND m.status='posted' AND NOT r.retired LIMIT 2
            """, (owner,turn,model)).fetchall()
        if len(roots) != 1:
            raise InferenceError(409, "branch_parent", "No unique GPU source for this CPU branch.")
        return roots[0]["codex_thread"]


async def terminal_branch(api, owner, parent, payload, tip, job=None):
    messages = payload["messages"]
    for i in range(len(messages) - 2, 0, -1):
        before, after = messages[i - 1:i + 1]
        text = after.get("content") or ""
        if (before.get("role") not in ("system", "developer")
                or not (before.get("content") or "").startswith("<side_conversation>")
                or after.get("role") != "user" or not text.startswith("Side conversation boundary.\n")):
            continue
        body, marker, turn = text.rpartition(BRANCH)
        if not marker:
            return False
        if (not parent or tip or i < 2 or messages[i-2].get("role") != "assistant"
                or messages[-1].get("role") != "user"):
            raise InferenceError(409, "branch_parent", "Use a separate child of a saved GPU turn.")
        turn, sep, command = turn.partition(" ")
        if sep:
            # A preparation must be an immediate child of the quoted GPU turn.
            # A plain prompt (including a pasted command) cannot opt into one.
            if (not PREPARE.fullmatch(command)
                    or messages[-1].get("content") != "Prepare the saved CPU branch."
                    or any(m["role"] == "assistant" for m in messages[i+1:])):
                raise InferenceError(400, "invalid_preparation", "Expected a quoted branch preparation.")
        elif not job:
            parent = await asyncio.to_thread(branch_source, api.store, owner, parent, uuid_value(turn),
                                             payload["model"], payload["model"] in api.transfer_profiles)
        if job and bool(sep) != (job["kind"] == "warm"):
            raise transfers.conflict()
        current, slot, version = await selected(api, owner, parent, payload, job)
        if turn != current["turn"] or payload["model"] != current["model"]:
            raise InferenceError(409, "stale_branch", "The selected GPU turn or CPU group changed.")
        plan = dict(tokens=current["saved_tokens"], version=version, side=i-1)
        snapshot = (job or {}).get("snapshot") or {}
        if "gpu" in snapshot or "prepared" in snapshot:
            if sep or any(m["role"] == "assistant" for m in messages[i+1:]):
                raise transfers.conflict()
            if "gpu" in snapshot:
                if messages[-1].get("content") != "Prepare the saved CPU branch.":
                    raise transfers.conflict()
                plan["gpu"] = snapshot["gpu"]
            else:
                plan["prepared"] = snapshot["prepared"]
        if sep:
            _, signature, limit = command.split()
            offer = current.get("branch")
            if not offer or not hmac.compare_digest(offer["quote"], signature):
                raise InferenceError(409, "stale_preparation", "The GPU save or quote changed. Check again.")
            if not offer["hold_cc"] <= int(limit) <= 2400000:
                raise InferenceError(409, "preparation_limit", "Preparation would exceed the approved limit.")
            plan = {"prepare": plan}
        # The original header stays frozen in the checkpoint. The child has no
        # callable tool interface. Keep every new permission and environment item.
        for field in ("tools", "tool_choice", "parallel_tool_calls"):
            payload.pop(field, None)
        after["content"] = body
        payload["pcc_branch"] = plan
        payload["max_tokens"] = 1 if sep or "gpu" in plan else min(128, payload.get("max_tokens", 128))
        payload.pop("prompt_cache_key", None)
        scope = api.meter.cache_scope(owner, parent, slot)
        digest = hashlib.sha256(metering.encode(payload)).hexdigest()
        payload["prompt_cache_key"] = f"pcc-read-v1.{scope}.automatic.{digest}"
        return True
    return False


async def prepare(api, owner, thread, fork_parent, tip, payload, job=None):
    if not thread:
        raise InferenceError(409, "checkpoint_required", "Start a GPU conversation on this machine first.")
    if (payload.get("stop") is not None or payload.get("chat_template_kwargs", {}).get("enable_thinking")
            or any(not isinstance(m.get("content", ""), (str, type(None))) for m in payload["messages"])):
        raise InferenceError(400, "checkpoint_profile", "CPU continuations support short text with thinking off.")
    if await terminal_branch(api, owner, fork_parent, payload, tip, job):
        return
    if job:
        raise transfers.conflict("A protected CPU branch needs a read-only boundary.")
    source = api.worker_groups[payload["model"][:-3] + "gpu"]
    parent = fork_parent or thread
    kind = "automatic"
    if tip and tip[1].startswith("pcc-tip-v1.use."):
        parent, kind = tip[0], "named"
    if tip and tip[1].startswith("pcc-tip-v1.save."):
        raise InferenceError(409, "gpu_save_required", "Use the GPU to save a named tip.")
    if kind == "automatic" and payload["model"] in getattr(api, "transfer_profiles", {}):
        root = await asyncio.to_thread(latest, api.store, owner, parent, api.meter.tariff)
        if root and root["worker_group"].endswith("-gpu") and root["cpu"] != payload["model"]:
            replica = await transfers.remote(api, owner, parent, payload["model"], root)
            return bind_payload(api, owner, parent, transfers.identity(replica), kind, payload)
    slots = source["deployments"]
    rows = await asyncio.gather(*(cache.contact(api, owner, parent, slot) for slot in slots))
    candidates = [(row[kind]["tokens"], slot) for slot, row in zip(slots, rows)
                  if row and kind in row and row[kind].get("tokens")]
    if not candidates:
        raise InferenceError(409, "checkpoint_missing", "No matching local GPU save. Continue on the GPU first.")
    _, slot = max(candidates)
    bind_payload(api, owner, parent, slot, kind, payload)


def bind_payload(api, owner, parent, slot, kind, payload):
    scope = api.meter.cache_scope(owner, parent, slot)
    payload.pop("prompt_cache_key", None)
    payload["max_tokens"] = min(128, payload.get("max_tokens", 128))
    digest = hashlib.sha256(metering.encode(payload)).hexdigest()
    payload["prompt_cache_key"] = f"pcc-read-v1.{scope}.{kind}.{digest}"


async def inspect_reader(api, slot, scope, version):
    """A free, non-generating probe over the same private link as paid work."""
    if slot in api.cpu_busy:
        return None
    token = metering.sign(api.meter.slots[slot][1], "cpu-http-v1", slot)
    try:
        async with api.client.post(
            f"http://127.0.0.1:{api.cpu_ports[slot]}/internal/pcc-ram",
            json={"scope":scope, "version":version},
            headers={"Authorization": "Bearer " + token}, allow_redirects=False,
            timeout=ClientTimeout(total=1.5),
        ) as reply:
            if reply.status != 200 or reply.headers.get("x-pcc-slot") != slot:
                return None
            row = await reply.json()
            if (not isinstance(row, dict) or set(row) != {"parent", "btw", "branch"}
                    or any(type(x) is not int or x < 0 for x in row.values())
                    or row["btw"] not in (0, 790) or row["branch"] > BRANCH_LIMIT
                    or row["parent"] + max(row["btw"],row["branch"]) > 321024
                    or (not row["parent"] and any(row.values()))):
                return None
            return row
    except (ClientError, TimeoutError, ValueError):
        return None


async def ram_status(api, owner, thread, copies):
    # Only report the current GPU save. Never disclose slot, path or identity keys.
    row = await asyncio.to_thread(latest, api.store, owner, thread, api.meter.tariff)
    if not row or not row["turn_id"] or not row["cpu"] or row["slot"] not in copies:
        return None
    group = api.worker_groups.get(row["cpu"], {})
    if "cpu_ports" not in group or group.get("maintenance"):
        return None
    return await reader_status(api, owner, thread, row["slot"], row["cpu"], row["turn_id"], copies[row["slot"]])


async def reader_status(api, owner, thread, slot, cpu, turn, copy):
    slots = api.worker_groups[cpu]["deployments"]
    scope = api.meter.cache_scope(owner, thread, slot)
    replies = await asyncio.gather(*(inspect_reader(api, s, scope, copy["version"]) for s in slots))
    checked = [r for r in replies if r and r["parent"] in (0, copy["tokens"])]
    return dict(worker=cpu, turn=turn, checked=len(checked), total=len(slots),
                **{k:max((r[k] for r in checked), default=0) for k in ("parent", "btw", "branch")})


async def dispatch(api, group, payload, timeout):
    # After a gateway restart, an idle reader may still have the exact side
    # instructions. Only inspect this already selected CPU group's own slots.
    inner = payload.get("prompt_cache_key", "").rpartition("pcc-read-v1.")[2]
    tag, _, rest = inner.partition(".")
    measured = {}
    if (len(group["deployments"]) > 1 and re.fullmatch("[a-f0-9]{64}", tag)
            and rest.startswith("automatic.")):
        plan = payload.get("pcc_branch", payload.get("pcc_prefill", {}))
        version = plan.get("prepare", plan).get("version", "")
        slots = group["deployments"]
        probes = await asyncio.gather(*(inspect_reader(api, s, tag, version) for s in slots))
        measured = {s:r for s, r in zip(slots, probes) if r}
    # Recheck availability after the await. Never reserve a slot during a probe.
    idle = [s for s in api.cpu_parents if s in group["deployments"] and s not in api.cpu_busy]
    profile = "branch" if "pcc_branch" in payload else "btw"
    def rank(s):
        cached = measured.get(s, {})
        return (bool(cached.get(profile)), bool(cached.get("parent")),
                bool(tag and api.cpu_parents[s] == tag))
    slot = max(idle, key=rank, default=None)
    if slot is None:
        raise InferenceError(429, "tier_busy", "The selected CPU group is busy.")
    api.cpu_busy.add(slot)
    try:
        secret = api.meter.slots[slot][1]
        token = metering.sign(secret, "cpu-http-v1", slot)
        response = await api.client.post(
            f"http://127.0.0.1:{api.cpu_ports[slot]}/v1/chat/completions", json=payload,
            headers={"Authorization": "Bearer " + token}, allow_redirects=False, **timeout,
        )
        if response.headers.get("x-pcc-slot") != slot:
            response.close()
            raise InferenceError(502, "wrong_worker", "The CPU worker could not be verified.")
        if response.status == 412 and "pcc_prefill" in payload:
            response.close()
            raise InferenceError(409, "already_prepared", "This CPU already has the prepared instructions.")
        if response.status == 409:
            response.close()
            raise InferenceError(409, "checkpoint_mismatch", "The GPU checkpoint does not cover this request.")
        if response.status == 200:
            del api.cpu_parents[slot]
            api.cpu_parents[slot] = tag or None
        return response
    finally:
        api.cpu_busy.discard(slot)


def latest(store, owner, thread, tariff):
    with store.transaction() as db:
        return db.execute("""
            SELECT r.codex_turn::text AS turn_id, r.worker_deployment AS slot,
                   r.worker_group, t.worker_group AS cpu, t.ram, t.disk, t.fresh,
                   t.accepted, t.input_premium, t.output_premium
            FROM request r LEFT JOIN token_rate t ON t.tariff=%s
                AND t.worker_group=regexp_replace(r.worker_group,'-gpu$','-cpu')
            WHERE r.owner=%s AND r.codex_thread=%s AND r.status='completed'
            ORDER BY r.started_at DESC, r.id DESC LIMIT 1
        """, (tariff, owner, thread)).fetchone()


def preparation_cost(row, tokens, new=790):
    """Price the template or its upper bound. Keep the normal one-token wallet reserve."""
    if type(tokens) is not int or not 4 <= tokens <= 321024 - new - 1:
        raise InferenceError(409, "invalid_parent", "This checkpoint cannot be prepared on CPU.")
    def cost(rate, output=0):
        return ((tokens * (rate + row["input_premium"]) +
                 new * (row["fresh"] + row["input_premium"]) + output + 999) // 1000)
    return dict(saved_tokens=tokens, new_tokens=new, disk_cc=cost(row["disk"]),
                ram_cc=cost(row["ram"]),
                hold_cc=cost(row["fresh"], row["accepted"] + row["output_premium"]))


async def quote(api, owner, parent, target=None):
    row = await asyncio.to_thread(latest, api.store, owner, parent, api.meter.tariff)
    if (not row or not row["turn_id"] or row["slot"] not in api.cache_ports
            or not row["worker_group"].endswith("-gpu") or not row["cpu"]
            or "cpu_ports" not in api.worker_groups.get(row["cpu"], {})):
        raise InferenceError(409, "no_cpu_parent", "Select a completed GPU turn with a local CPU reader.")
    if target and target != row["cpu"]:
        replica = await transfers.remote(api, owner, parent, target, row)
        rates = await asyncio.to_thread(transfers.prices, api.store, api.meter.tariff, target)
        if not rates:
            raise transfers.conflict()
        row = dict(row, **rates, slot=transfers.identity(replica))
        copy = dict(tokens=replica["tokens"], version=replica["version"])
    else:
        api.require_enabled(row["cpu"])
        data = await cache.contact(api, owner, parent, row["slot"])
        if not data or not data.get("automatic"):
            raise InferenceError(409, "checkpoint_missing", "No current automatic GPU save is available.")
        copy = data["automatic"]
    prices = preparation_cost(row, copy["tokens"])
    fields = [owner, str(parent), row["turn_id"], row["slot"], copy["version"], api.meter.tariff, prices]
    public = dict(thread=str(parent), action="quote-cpu", model=row["cpu"], turn=row["turn_id"],
                  quote=metering.sign(api.meter.dispatch_key, "prepare-side-v1", fields), **prices)
    # Workspace and permission text vary. Quote an upper bound and let the
    # worker reserve only its measured instruction count before computing.
    if copy["tokens"] + BRANCH_LIMIT + 1 <= 321024:
        branch = preparation_cost(row, copy["tokens"], BRANCH_LIMIT)
        branch["max_new_tokens"] = branch.pop("new_tokens")
        public["branch"] = dict(branch, quote=metering.sign(
            api.meter.dispatch_key, "prepare-readonly-v1", [*fields, row["cpu"], branch]))
    return public, row["slot"], copy["version"]


async def prepare_terminal(api, owner, parent, payload, order, job=None):
    if (not parent or not isinstance(order, dict) or set(order) != {"quote", "max_cc", "thread", "turn"}
            or order["thread"] != str(parent) or type(order["max_cc"]) is not int
            or not 1 <= order["max_cc"] <= 2400000 or payload.get("stream") or payload.get("tools")
            or payload.get("max_tokens") != 1 or payload.get("prompt_cache_key")
            or payload["messages"] != [{"role":"user", "content":"Prepare Qcodex CPU side instructions."}]):
        raise InferenceError(400, "invalid_preparation", "Expected a quoted, bounded CPU preparation.")
    current, slot, version = await selected(api, owner, parent, payload, job)
    if (order["quote"] != current["quote"] or payload["model"] != current["model"]
            or order["turn"] != current["turn"]):
        raise InferenceError(409, "stale_preparation", "The GPU save or quote changed. Check again.")
    if current["hold_cc"] > order["max_cc"]:
        raise InferenceError(409, "preparation_limit", "Preparation would exceed the approved limit.")
    scope = api.meter.cache_scope(owner, parent, slot)
    payload["pcc_prefill"] = dict(tokens=current["saved_tokens"], version=version)
    digest = hashlib.sha256(metering.encode(payload)).hexdigest()
    payload["prompt_cache_key"] = f"pcc-read-v1.{scope}.automatic.{digest}"

async def selected(api, owner, parent, payload, job):
    if not job:
        return await quote(api, owner, parent, target=payload["model"])
    saved = job["snapshot"]
    return saved["quote"], saved["slot"], saved["version"]
