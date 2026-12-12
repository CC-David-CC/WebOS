import json
import unittest
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from webos_inference import InferenceAPI, metering


class TurnUsage(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.api = InferenceAPI(Mock(), "http://localhost", "key",
                                {"qwen4-llm-49-cpu": {"deployments": ["slot"]}})
        self.api.key = AsyncMock(return_value={"owner": "owner"})
        self.thread, self.turn = uuid4(), uuid4()
        self.req = Mock(query=dict(thread=str(self.thread), turn=str(self.turn)))

    async def test_scope_is_explicit_and_account_bound(self):
        with patch.object(metering, "goal_usage", return_value={"goal":"old"}) as old:
            self.assertEqual(json.loads((await self.api.goal_usage(self.req)).text), {"goal":"old"})
            old.assert_called_once_with(self.api.store, "owner", None, self.thread, self.turn)
        self.req.query["scope"] = "turn"
        with patch.object(metering, "turn_usage", return_value={"scope":"turn"}) as single:
            result = await self.api.goal_usage(self.req)
            self.assertEqual(result.status, 200)
            self.assertEqual(result.headers["Cache-Control"], "no-store")
            single.assert_called_once_with(self.api.store, "owner", self.thread, self.turn)

    async def test_bad_requests(self):
        for query in (dict(scope="turn", goal=str(uuid4())), dict(scope="turn",thread=str(uuid4())),
                      dict(self.req.query,scope="wrong")):
            self.assertEqual((await self.api.goal_usage(Mock(query=query))).status, 400)
