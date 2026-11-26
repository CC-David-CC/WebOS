"""Dispatch bounded text requests to a fixed private GPU adapter."""

import json
import os
from pathlib import Path
import subprocess

MAX_REPLY = 64 * 1024


def validate(payload):
    if set(payload) != {"prompt"} or not isinstance(payload["prompt"], str) or not 1 <= len(payload["prompt"].strip()) <= 3000:
        raise ValueError("Enter a prompt of up to 3,000 characters.")


def render_text(payload):
    validate(payload)
    command = os.environ.get("WEBOS_TEXT_RENDER_COMMAND")
    if not command or not Path(command).is_absolute():
        raise RuntimeError("Text worker unavailable")
    try:
        proc = subprocess.run([command], input=json.dumps(payload).encode(), stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=120, check=False)
    except subprocess.TimeoutExpired as exc:
        raise ConnectionError("Text worker exit unconfirmed") from exc
    if proc.returncode == 255 or proc.returncode < 0:
        raise ConnectionError("Text worker exit unconfirmed")
    if proc.returncode or not 1 <= len(proc.stdout) <= MAX_REPLY:
        raise RuntimeError("Text worker failed")
    result = json.loads(proc.stdout)
    if not isinstance(result, dict) or set(result) != {"text"} or not isinstance(result["text"], str) or not result["text"].strip():
        raise RuntimeError("Invalid text worker response")
    return result
