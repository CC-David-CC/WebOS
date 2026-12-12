import unittest
from unittest.mock import AsyncMock, Mock

from webos_inference import InferenceAPI, normalize
from webos_inference.store import InferenceError

CPU = "qwen4-example-cpu"
GROUPS = {CPU: {"deployments":["slot-one"]}}


class WorkerPlacement(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.api = InferenceAPI(None, "http://127.0.0.1/v1", "test", GROUPS)
        self.body = {"model":CPU, "messages":[{"role":"user","content":"question"}]}
        self.api.client = AsyncMock()

    def test_controls_and_public_tags(self):
        payload, _ = normalize(self.body, GROUPS)
        self.assertFalse(payload["chat_template_kwargs"]["enable_thinking"])
        with self.assertRaises(InferenceError):
            normalize({**self.body, "metadata":{"tags":["caller"]}},GROUPS)

    async def test_requires_deployment_proof(self):
        reply = Mock(status=200, headers={"x-litellm-model-id":"slot-other"})
        self.api.client.post.return_value = reply
        with self.assertRaises(InferenceError):
            await self.api.upstream(self.body)
        reply.close.assert_called_once()
        sent = self.api.client.post.await_args.kwargs["json"]
        self.assertEqual((sent["model"],sent["metadata"]),(CPU,{"tags":["&"+CPU]}))
        timeout = self.api.client.post.await_args.kwargs["timeout"]
        self.assertGreater(timeout.sock_read, 380)
        self.assertLessEqual(timeout.sock_read, timeout.total)

    async def test_selected_group_never_falls_back(self):
        self.api.client.post.return_value = Mock(status=429)
        with self.assertRaises(InferenceError) as result:
            await self.api.upstream(self.body)
        self.assertEqual(result.exception.status,429)
        self.api.client.post.assert_awaited_once()

    async def test_retired_routes_rejected_before_dispatch(self):
        for speed in ("xslow", "slow", "fast", "xfast"):
            body = {**self.body, "model": "qwen4-" + speed}
            with self.assertRaises(InferenceError) as result:
                normalize(body, GROUPS)
            self.assertEqual(result.exception.status, 404)
            with self.assertRaises(InferenceError):
                await self.api.upstream(body)
        self.api.client.post.assert_not_awaited()

    async def test_maintenance_rejects_before_admission_and_hides_placement(self):
        from aiohttp import web
        from aiohttp.test_utils import TestClient, TestServer
        from unittest.mock import patch
        from uuid import uuid4
        gpu = "qwen4-example-gpu"
        store = Mock()
        store.authenticate.return_value = {"owner": "test"}
        groups = {CPU: {**GROUPS[CPU], "maintenance": True}, gpu: {"deployments": ["slot-two"]}}
        api = InferenceAPI(store, "http://127.0.0.1/v1", "test", groups)
        api.client = AsyncMock()
        app = web.Application()
        app.router.add_get("/models", api.models)
        app.router.add_get("/placement", api.worker_placement)
        app.router.add_post("/chat", api.chat)
        async with TestClient(TestServer(app)) as client:
            rows = (await (await client.get("/models")).json())["data"]
            self.assertEqual([r["webos"]["slots"] for r in rows], [0, 1])
            self.assertEqual([r["webos"]["maintenance"] for r in rows], [True, False])
            with patch("webos_inference.placement.last_completed", return_value={"worker_group":gpu}):
                pin = await (await client.get(f"/placement?thread={uuid4()}")).json()
                self.assertIsNone(pin["cpu"])
                self.assertEqual(pin["gpu"], gpu)
            response = await client.post("/chat", json=self.body)
            self.assertEqual(response.status, 503)
            self.assertEqual((await response.json())["error"]["code"], "worker_maintenance")
        with self.assertRaises(InferenceError):
            await api.upstream(self.body)
        api.client.post.assert_not_awaited()
        store.admit.assert_not_called()
        with self.assertRaises(ValueError):
            InferenceAPI(None, "http://router", "test", {CPU: {**GROUPS[CPU], "maintenance":"false"}})
