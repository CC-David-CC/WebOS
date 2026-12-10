"""Bind an explicitly saved QCodex turn to the account and tier that supplied it."""
import asyncio
import hashlib
import json
import re
import uuid

PREFIX = "pcc-tip-v1."
MARKER = re.compile(r"QCodex saved tip v1 ([0-9a-f-]{36})\n")
TIERS = {"qwen4-fast", "qwen4-xfast"}


def queues(speeds, groups):
    result = {}
    for speed in speeds:
        members = {name: len(group["deployments"]) for name, group in groups.items()
                   if group["tier"] == speed and speed.startswith("qwen4-")}
        if not members and speed not in TIERS:
            continue
        for name, capacity in members.items():
            result[name] = asyncio.Semaphore(capacity)
        if len(members) == 1:
            # A speed with one physical group has the same waiters under either name.
            result[speed] = result[next(iter(members))]
        else:
            result[speed] = asyncio.Semaphore(sum(members.values()) or 1)
    return result


def is_side_conversation(messages):
    return any(prev.get("role") in ("system", "developer")
               and isinstance(prev.get("content"), str)
               and prev["content"].startswith("<side_conversation>")
               and msg.get("role") == "user" and isinstance(msg.get("content"), str)
               and msg["content"].startswith("Side conversation boundary.\n")
               for prev, msg in zip(messages, messages[1:]))


def saved_tip(payload, owner, enabled_tiers=TIERS, *, fork_parent=None):
    if payload["model"] not in enabled_tiers:
        return None
    messages = payload["messages"]
    for index in reversed(range(len(messages))):
        message = messages[index]
        text = message.get("content")
        if message["role"] != "user" or not isinstance(text, str):
            continue
        match = MARKER.match(text)
        if match is None:
            continue
        try:
            tip_id = str(uuid.UUID(match[1]))
        except ValueError:
            continue
        if tip_id != match[1]:
            continue
        tail = messages[index + 1:]
        if not tail:
            operation = "save"
        elif (len(tail) >= 4 and tail[0]["role"] == "assistant"
              and tail[1]["role"] in ("system", "developer")
              and isinstance(tail[1].get("content"), str)
              and tail[1]["content"].startswith("<side_conversation>")
              and tail[2]["role"] == "user" and isinstance(tail[2].get("content"), str)
              and tail[2]["content"].startswith("Side conversation boundary.\n")):
            operation = "use"
        elif (fork_parent is not None and str(fork_parent) == tip_id and len(tail) >= 2
              and tail[0]["role"] == "assistant" and tail[-1]["role"] == "user"
              and all(m["role"] in ("system", "developer", "user") for m in tail[1:-1])):
            operation = "use"
        else:
            return None
        identity = [1, owner, payload["model"], payload.get("tools"), messages[:index + 1],
                    payload.get("chat_template_kwargs")]
        digest = hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False,
                                          separators=(",", ":")).encode()).hexdigest()
        return tip_id, PREFIX + operation + "." + digest
    return None
