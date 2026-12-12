import io
import unittest
from unittest.mock import Mock, patch

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from webos_inference import BODY_BYTES, InferenceAPI


class RequestSizeTest(unittest.IsolatedAsyncioTestCase):
    async def test_exact_and_oversize_before_billing(self):
        self.assertEqual(BODY_BYTES, 128 * 1024 * 1024)
        limit = 1024 * 1024
        store = Mock()
        api = InferenceAPI(store, "http://router/v1", "test", {"qwen4-llm-49-gpu": {"deployments": ["worker"]}})
        app = web.Application()
        app.router.add_post("/v1/chat/completions", api.chat)
        body = b"{}".ljust(limit)

        async def chunks():
            yield body
            yield b" "

        with patch("webos_inference.BODY_BYTES", limit):
            async with TestClient(TestServer(app)) as client:
                for data, status, code in ((io.BytesIO(body), 404, "model_not_found"),
                                           (io.BytesIO(body + b" "), 413, "request_too_large"),
                                           (chunks(), 413, "request_too_large")):
                    async with client.post("/v1/chat/completions", data=data,
                                           headers={"Content-Type": "application/json"}) as reply:
                        self.assertEqual(reply.status, status)
                        self.assertEqual((await reply.json())["error"]["code"], code)
        store.admit.assert_not_called()
