"""Resolve WebOS Chat's stable model group to existing LiteLLM admission slots."""
import json
import os
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Lock
from urllib.request import urlopen

MODEL = 'qwen4-chat'
CATALOG = Path(os.environ.get('WEBOS_CHAT_ROUTES', '/etc/qwen4-router/chat-routes.json'))
_lock = Lock()
_active = Counter()
_last = Counter()
_sequence = 0


def catalog():
    return json.loads(CATALOG.read_text())


def selection(name):
    if not isinstance(name, str):
        raise ValueError('Invalid Chat model')
    if name != MODEL and not re.fullmatch(r'qwen4-[a-z0-9-]+-(?:cpu|gpu)', name):
        raise ValueError('Choose a current Chat model or start a new chat.')
    if name not in catalog()['models']:
        raise ValueError('Unavailable Chat model')
    return name


def healthy(item):
    name, port = item
    try:
        with urlopen(f'http://127.0.0.1:{port}/health', timeout=1.5) as response:
            status = json.load(response)
            if status.get('status') == 'ok' and status.get('loaded') is True:
                return name
    except (ValueError, OSError):
        pass
    return None


@contextmanager
def route(name):
    global _sequence
    config = catalog()
    if name == MODEL:
        if any(worker not in config['models'] or not re.fullmatch(r'qwen4-[a-z0-9-]+-gpu', worker)
               for worker in config['auto']):
            raise ValueError('Invalid automatic Chat route')
        with ThreadPoolExecutor(max_workers=8) as pool:
            ready = list(filter(None, pool.map(healthy, config['auto'].items())))
        if not ready:
            raise ValueError('No healthy Chat worker')
    elif name in config['models'] and re.fullmatch(r'qwen4-[a-z0-9-]+-(?:cpu|gpu)', name):
        ready = [name]
    else:
        raise ValueError('Chat model removed')
    with _lock:
        chosen = min(ready, key=lambda m: (_active[m], _last[m]))
        _active[chosen] += 1
        _sequence += 1
        _last[chosen] = _sequence
    try:
        yield config['base'] + '/chat/completions', chosen
    finally:
        with _lock:
            _active[chosen] -= 1
