"""Validate client-side Chat Completions functions and collect streamed calls."""

import re

from .store import InferenceError


NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")
CALL_LIMIT = 128


def invalid(message):
    return InferenceError(400, "invalid_request", message)


def text(value):
    if not isinstance(value, str) or "\x00" in value:
        raise invalid("Expected a text string.")
    value.encode("utf-8")
    return value


def valid_id(value):
    return isinstance(value, str) and 0 < len(value) <= 256 and value.isascii() and value.isprintable() and not any(c.isspace() for c in value)


def valid_name(value):
    return isinstance(value, str) and NAME.fullmatch(value)


def tool_options(body):
    tools = body.get("tools", [])
    if not isinstance(tools, list) or len(tools) > CALL_LIMIT:
        raise invalid("Supply at most 128 function definitions.")
    names = set()
    for tool in tools:
        if not isinstance(tool, dict) or set(tool) != {"type", "function"} or tool["type"] != "function":
            raise invalid("Only client-side function tools are supported.")
        fn = tool["function"]
        if (not isinstance(fn, dict) or fn.keys() - {"name", "description", "parameters", "strict"}
                or not valid_name(fn.get("name")) or fn["name"] in names
                or not isinstance(fn.get("parameters", {}), dict)
                or fn.get("strict") is not None and type(fn["strict"]) is not bool):
            raise invalid("Invalid or duplicate function definition.")
        text(fn.get("description", ""))
        names.add(fn["name"])
    choice = body.get("tool_choice", "auto")
    if isinstance(choice, dict):
        fn = choice.get("function")
        if (set(choice) != {"type", "function"} or choice["type"] != "function"
                or not isinstance(fn, dict) or set(fn) != {"name"}
                or not valid_name(fn["name"]) or fn["name"] not in names):
            raise invalid("tool_choice must select a declared function.")
    elif choice not in ("auto", "none", "required") or (choice == "required" and not names):
        raise invalid("Invalid tool_choice.")
    if "parallel_tool_calls" in body and type(body["parallel_tool_calls"]) is not bool:
        raise invalid("parallel_tool_calls must be a boolean.")
    if "prompt_cache_key" in body and len(text(body["prompt_cache_key"])) > 256:
        raise invalid("Invalid prompt_cache_key.")


def tool_call_ids(calls):
    if not isinstance(calls, list) or not 1 <= len(calls) <= CALL_LIMIT:
        raise invalid("Invalid tool_calls list.")
    ids = set()
    for call in calls:
        if (not isinstance(call, dict) or call.get("type") != "function" or not valid_id(call.get("id"))
                or call["id"] in ids or not isinstance(call.get("function"), dict)):
            raise invalid("Invalid function call or duplicate tool call ID.")
        fn = call["function"]
        if not valid_name(fn.get("name")):
            raise invalid("Invalid function name.")
        text(fn.get("arguments"))
        ids.add(call["id"])
    return ids


def message_content(content):
    if isinstance(content, list):
        if not all(isinstance(p, dict) and set(p) == {"type", "text"} and p["type"] == "text" for p in content):
            raise invalid("Only text content parts are supported.")
        return "".join(text(p["text"]) for p in content)
    return text(content)


def normalize_messages(messages, qwen):
    if not isinstance(messages, list) or not 1 <= len(messages) <= 4096:
        raise invalid("Supply 1 to 4096 messages.")
    normalized = []
    pending = set()
    for item in messages:
        if not isinstance(item, dict):
            raise invalid("Invalid message.")
        role = item.get("role")
        allowed = {"role", "content"}
        if role == "tool":
            allowed.add("tool_call_id")
            call_id = item.get("tool_call_id")
            if not valid_id(call_id) or call_id not in pending:
                raise invalid("Tool results must match a pending tool call ID.")
            pending.remove(call_id)
        elif role in ("system", "developer", "user", "assistant"):
            if pending:
                raise invalid("A tool result is required for each pending call.")
            if role == "assistant":
                allowed.add("tool_calls")
                if qwen:
                    allowed.add("reasoning_content")
        else:
            raise invalid("Invalid message role.")
        if item.keys() - allowed:
            raise invalid("Unsupported message fields.")
        msg = dict(item)
        if role == "developer":
            msg["role"] = "system"
        if "reasoning_content" in msg:
            text(msg["reasoning_content"])
        if "tool_calls" in msg:
            pending = tool_call_ids(msg["tool_calls"])
        if not (msg.get("tool_calls") and msg.get("content") is None):
            msg["content"] = message_content(msg.get("content"))
        normalized.append(msg)
    if pending:
        raise invalid("Supply tool results before requesting the next completion.")
    return normalized


def message_length(msg):
    length = len(msg.get("content") or "") + len(msg.get("reasoning_content") or "")
    for call in msg.get("tool_calls") or []:
        length += len(call["function"]["name"]) + len(call["function"]["arguments"])
    return length


def collect_calls(calls, deltas):
    if not isinstance(deltas, list):
        raise ValueError("Invalid tool-call delta.")
    for delta in deltas:
        index = delta.get("index") if isinstance(delta, dict) else None
        if type(index) is not int or not 0 <= index < CALL_LIMIT:
            raise ValueError("Invalid tool-call index.")
        call = calls.setdefault(index, {"id": "", "type": "function", "function": {"name": "", "arguments": []}})
        if delta.get("type") not in (None, "function"):
            raise ValueError("Unsupported tool-call type.")
        for field, target in (("id", call), ("name", call["function"])):
            part = delta.get("id") if field == "id" else (delta.get("function") or {}).get("name")
            if part:
                if not isinstance(part, str):
                    raise ValueError("Invalid tool-call identifier.")
                target[field] += part
                if len(target[field]) > 256:
                    raise ValueError("Tool-call identifier too long.")
        arguments = (delta.get("function") or {}).get("arguments")
        if arguments is not None:
            if not isinstance(arguments, str):
                raise ValueError("Invalid tool-call arguments.")
            call["function"]["arguments"].append(arguments)
