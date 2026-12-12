"""Opt-in same-host PCC requests. Workers also verify the signed payload before restoring."""
import hashlib
import re
from .chat_tools import invalid
from .metering import encode, sign
from .tips import is_side_conversation

PREFIX = "pcc-session-v1."
HEADER = "X-WebOS-Checkpoint"


def action_for(headers):
    values = headers.getall(HEADER, [])
    if not values:
        return None
    if len(values) != 1 or values[0] not in {"record", "prepare", "continue"}:
        raise invalid("Choose one checkpoint operation.")
    return values[0]


def budget(headers, action):
    values = headers.getall("X-WebOS-Prepare-Max-CC", [])
    if action != "prepare":
        if values:
            raise invalid("A preparation limit applies only to preparation.")
        return None
    if len(values) != 1 or not re.fullmatch("[1-9][0-9]{0,6}", values[0]) or int(values[0]) > 2400000:
        raise invalid("Set one positive X-WebOS-Prepare-Max-CC limit.")
    return int(values[0])


def bound(store, tariff, group, cap):
    with store.transaction() as db:
        rate = db.execute("""
            SELECT greatest(disk, ram) AS restore, fresh + input_premium AS evaluate
            FROM token_rate WHERE tariff=%s AND worker_group=%s
            """, (tariff, group)).fetchone()
    if not rate or rate["restore"] >= rate["evaluate"]:
        raise invalid("Preparation requires a compatible rate card.")
    return f".{cap}.{rate['restore']}.{rate['evaluate']}"


def scope(dispatch_key, owner, action, payload):
    model = payload["model"]
    host, processor = model.rsplit("-", 1)
    if not owner or not host or processor not in ("gpu", "cpu"):
        raise invalid("Unknown checkpoint host or account.")
    if action not in ("record", "prepare", "continue") or (processor == "cpu" and action != "continue"):
        raise invalid("Only a GPU can record or prepare a parent.")
    if payload.get("prompt_cache_key") is not None:
        raise invalid("A checkpoint operation cannot select a private cache key.")
    if payload.get("stream") or payload.get("temperature") != 0 or payload.get("stop") is not None:
        raise invalid("Checkpoint continuations require non-streaming greedy decoding with default stops.")
    if payload.get("chat_template_kwargs", {}).get("enable_thinking"):
        raise invalid("Thinking is unavailable for this checkpoint profile.")
    if payload["max_tokens"] > 1024 or any(not isinstance(m.get("content"), str) for m in payload["messages"]):
        raise invalid("Checkpoint requests require text and at most 1024 output tokens.")
    if action == "prepare" and (payload["max_tokens"] != 1 or not is_side_conversation(payload["messages"])):
        raise invalid("Preparation requires a side conversation and a one-token authorization limit.")
    namespace = sign(dispatch_key, "pcc-owner-v1", [owner, host])
    digest = hashlib.sha256(encode(dict(payload, stream=False))).hexdigest()
    return f"{PREFIX}{action}.{namespace}.{digest}"
