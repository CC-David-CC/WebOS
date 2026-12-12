"""Route explicit CPU continuations to metered readers on the GPU's own host."""

import asyncio
import hashlib

from . import cache, metering
from .store import InferenceError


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


async def prepare(api, owner, thread, fork_parent, tip, payload):
    if not thread:
        raise InferenceError(409, "checkpoint_required", "Start a GPU conversation on this machine first.")
    if (payload.get("stop") is not None or payload.get("chat_template_kwargs", {}).get("enable_thinking")
            or any(not isinstance(m.get("content", ""), (str, type(None))) for m in payload["messages"])):
        raise InferenceError(400, "checkpoint_profile", "CPU continuations support short text with thinking off.")
    source = api.worker_groups[payload["model"][:-3] + "gpu"]
    parent = fork_parent or thread
    kind = "automatic"
    if tip and tip[1].startswith("pcc-tip-v1.use."):
        parent, kind = tip[0], "named"
    if tip and tip[1].startswith("pcc-tip-v1.save."):
        raise InferenceError(409, "gpu_save_required", "Use the GPU to save a named tip.")
    slots = source["deployments"]
    rows = await asyncio.gather(*(cache.contact(api, owner, parent, slot) for slot in slots))
    candidates = [(row[kind]["tokens"], slot) for slot, row in zip(slots, rows)
                  if row and kind in row and row[kind].get("tokens")]
    if not candidates:
        raise InferenceError(409, "checkpoint_missing", "No matching local GPU save. Continue on the GPU first.")
    _, slot = max(candidates)
    scope = api.meter.cache_scope(owner, parent, slot)
    payload.pop("prompt_cache_key", None)
    payload["max_tokens"] = min(128, payload.get("max_tokens", 128))
    digest = hashlib.sha256(metering.encode(payload)).hexdigest()
    payload["prompt_cache_key"] = f"pcc-read-v1.{scope}.{kind}.{digest}"


async def dispatch(api, group, payload, timeout):
    # Prefer the last successful reader of a parent. Otherwise give the longest
    # idle slot a turn. This is a scheduling hint only. Readers verify every hit.
    tag = payload.get("prompt_cache_key", "").rpartition("pcc-read-v1.")[2].split(".")[0]
    idle = [s for s in api.cpu_parents if s in group["deployments"] and s not in api.cpu_busy]
    slot = next((s for s in idle if tag and api.cpu_parents[s] == tag), idle[0] if idle else None)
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
        if response.status == 409:
            response.close()
            raise InferenceError(409, "checkpoint_mismatch", "The GPU checkpoint does not cover this request.")
        if response.status == 200:
            del api.cpu_parents[slot]
            api.cpu_parents[slot] = tag or None
        return response
    finally:
        api.cpu_busy.discard(slot)
