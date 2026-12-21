"""Validate client-side Chat Completions functions and collect streamed calls."""

import base64
import binascii
import io
import re

from PIL import Image

from .store import InferenceError


NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")
# The menu of available functions may cover several app namespaces.
# Bound the number of calls emitted in one reply independently.
TOOL_DEFINITION_LIMIT = 1024
CALL_LIMIT = 128
VISION_MODELS = ("qwen4-slow", "qwen4-fast", "qwen4-xfast")
IMAGE_FORMATS = {"data:image/png;base64": "PNG", "data:image/jpeg;base64": "JPEG",
                 "data:image/webp;base64": "WEBP", "data:image/gif;base64": "GIF"}
MAX_IMAGES = 64
MAX_IMAGE_PIXELS = 64_000_000
MAX_REQUEST_PIXELS = 128_000_000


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
    if not isinstance(tools, list) or len(tools) > TOOL_DEFINITION_LIMIT:
        raise invalid(f"Supply at most {TOOL_DEFINITION_LIMIT} function definitions.")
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


def image_pixels(image):
    if (not isinstance(image, dict) or image.keys() - {"url", "detail"}
            or image.get("detail", "auto") not in ("auto", "low", "high") or not isinstance(image.get("url"), str)):
        raise invalid("Expected an image_url object with a url and optional detail.")
    header, _, data = image["url"].partition(",")
    fmt = IMAGE_FORMATS.get(header)
    if not fmt or not data:
        raise invalid("Send an embedded base64 PNG, JPEG, WebP or GIF data URL.")
    try:
        raw = base64.b64decode(data, validate=True)
        with Image.open(io.BytesIO(raw), formats=[fmt]) as picture:
            pixels = picture.width * picture.height
            if pixels > MAX_IMAGE_PIXELS:
                raise invalid(f"An image exceeds the {MAX_IMAGE_PIXELS / 1_000_000:g} megapixel limit.")
            picture.verify()
    except (binascii.Error, OSError, SyntaxError, ValueError, EOFError, Image.DecompressionBombError):
        raise invalid("Invalid image data for the declared image format.") from None
    return pixels


def message_content(content, model, role, images):
    if not isinstance(content, list):
        return text(content)
    strings = []
    for part in content:
        if isinstance(part, dict) and set(part) == {"type", "text"} and part["type"] == "text":
            strings.append(text(part["text"]))
        elif isinstance(part, dict) and set(part) == {"type", "image_url"} and part["type"] == "image_url":
            if model not in VISION_MODELS:
                raise invalid(f"Image input requires explicitly selecting one of {', '.join(VISION_MODELS)}.")
            if role not in ("user", "tool"):
                raise invalid("Image input belongs in user messages or matched tool results.")
            if len(images) >= MAX_IMAGES:
                raise invalid(f"Supply at most {MAX_IMAGES} images per request.")
            images.append(part["image_url"])
        else:
            raise invalid("Unsupported message content part.")
    return "".join(strings) if len(strings) == len(content) else content


def normalize_messages(messages, qwen, model):
    if not isinstance(messages, list) or not 1 <= len(messages) <= 4096:
        raise invalid("Supply 1 to 4096 messages.")
    normalized = []
    images = []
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
        content = msg.get("content")
        if not (msg.get("tool_calls") and content is None):
            if role == "assistant" and content is None and msg.get("reasoning_content"):
                content = ""
            msg["content"] = message_content(content, model, role, images)
        normalized.append(msg)
    if pending:
        raise invalid("Supply tool results before requesting the next completion.")
    if sum(image_pixels(image) for image in images) > MAX_REQUEST_PIXELS:
        raise invalid(f"Images exceed the {MAX_REQUEST_PIXELS / 1_000_000:g} megapixel request limit.")
    return normalized


def message_length(msg):
    content = msg.get("content") or ""
    length = (sum(len(p["text"]) for p in content if p["type"] == "text")
              if isinstance(content, list) else len(content))
    length += len(msg.get("reasoning_content") or "")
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
