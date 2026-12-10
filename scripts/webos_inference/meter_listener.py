"""Private loopback control channel for worker spending authorizations and receipts."""
import asyncio
import json
from pathlib import Path

from aiohttp import web

from .metering import Metering
from .store import InferenceError


def load(path, credentials):
    data = json.loads(Path(path).read_text())
    def key(name):
        if not isinstance(name, str) or Path(name).name != name:
            raise ValueError("Invalid systemd credential name")
        return (credentials/name).read_bytes()
    slots = {slot:(entry["group"], key(entry["credential"])) for slot,entry in data["slots"].items()}
    return Metering(data["tariff"], key(data["dispatch_credential"]), slots), frozenset(data["models"])


def application(meter, store):
    app = web.Application(client_max_size=16384)

    async def handle(request):
        try:
            payload = await request.json()
            result = await asyncio.to_thread(meter.event, store, request.match_info["operation"], payload,
                                             request.headers.get("X-Worker-Signature"))
        except InferenceError as exc:
            return web.json_response({"error":exc.code}, status=exc.status)
        except (ValueError, UnicodeError):
            return web.json_response({"error":"invalid_worker_event"},status=400)
        return web.json_response(result,headers={"Cache-Control":"no-store"})

    app.router.add_post("/internal/inference-meter/{operation:authorize|receipt}",handle)
    return app
