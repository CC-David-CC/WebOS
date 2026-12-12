"""Run the metered WebOS API independently of the desktop server."""

import os

from aiohttp import web

from . import BODY_BYTES, InferenceAPI, configured


def application():
    if os.environ.get("WEBOS_INFERENCE_ROLE") != "standalone":
        raise RuntimeError("Select the standalone inference role explicitly")
    api = configured()
    if not isinstance(api, InferenceAPI) or not api.meter or not api.meter_port:
        raise RuntimeError("Standalone inference requires worker metering")
    app = web.Application(client_max_size=BODY_BYTES)
    api.register(app)
    return app


def main():
    port = int(os.environ["WEBOS_INFERENCE_HTTP_PORT"])
    if not 1024 <= port <= 65535:
        raise ValueError("Invalid private inference port")
    web.run_app(application(), host="127.0.0.1", port=port, access_log=None, shutdown_timeout=920)


if __name__ == "__main__":
    main()
