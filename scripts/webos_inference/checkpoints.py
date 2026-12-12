"""Opt-in same-host PCC requests. Workers also verify the signed payload before restoring."""
import hashlib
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
    digest = hashlib.sha256(encode(payload)).hexdigest()
    return f"{PREFIX}{action}.{namespace}.{digest}"
