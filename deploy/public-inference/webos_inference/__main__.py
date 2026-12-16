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
    from . import drain
    directory = os.environ.get("WEBOS_INFERENCE_DRAIN_DIRECTORY")
    if directory is not None:
        gate = api.drain_gate = drain.Gate(api, directory)
        app.cleanup_ctx.append(gate.owner)
        app.on_shutdown.append(gate.shutdown)
        drain.observe(api, app)
    api.register(app)
    from . import webui, placement, api_error
    import asyncio

    @api_error
    async def get_receipts(api,request):
        key=await api.key(request)
        if request.method == "DELETE":
            drain.require_open(api)
        thread=placement.uuid_value(request.match_info['thread'])
        result=await asyncio.to_thread(webui.conversation,api.store,key,thread,request.method=='DELETE')
        return web.json_response(result,headers={'Cache-Control':'private, no-store'})
    async def receipts(request):
        return await get_receipts(api,request)
    for method in ('GET','DELETE'):
        app.router.add_route(method,'/v1/webui-receipts/{thread}',receipts)
    async def chat_control(_):
        from .chatlink import start
        runner=await start(api)
        try:
            yield
        finally:
            await runner.cleanup()
    app.cleanup_ctx.append(chat_control)
    if directory is not None:
        app.cleanup_ctx.append(gate.control)
    return app


def main():
    port = int(os.environ["WEBOS_INFERENCE_HTTP_PORT"])
    if not 1024 <= port <= 65535:
        raise ValueError("Invalid private inference port")
    web.run_app(application(), host="127.0.0.1", port=port, access_log=None, shutdown_timeout=920)


if __name__ == "__main__":
    main()
