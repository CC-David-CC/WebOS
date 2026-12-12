import unittest
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock
from uuid import uuid4
from webos_inference import cache, InferenceError
from webos_inference.metering import Metering


class Cache(unittest.IsolatedAsyncioTestCase):
    async def test_preview_scope_and_expiry(self):
        meter = Metering("fixture", b"d"*32, {"slot": ("worker", b"k"*32)})
        api = SimpleNamespace(store=None, meter=meter, cache_ports={"slot": 1234})
        thread = uuid4()
        inventory = ([dict(worker_slot="slot", worker_group="worker", rate=1200)], False)
        entry = dict(tokens=200, bytes=90, version="v1")
        worker = AsyncMock(return_value=dict(automatic=entry, named=entry))
        with patch.object(cache, "inventory", return_value=inventory), patch.object(cache, "contact", worker):
            row = await cache.manage(api, "owner", thread, "preview", "")
            self.assertEqual(row["copies"][0]["cold_input_cc"], 240)
            for owner, target in [("other",thread), ("owner",uuid4())]:
                with self.assertRaises(InferenceError):
                    await cache.manage(api, owner, target, "clear", row["confirm"])
            with patch.object(cache.time, "time", return_value=120), self.assertRaises(InferenceError):
                await cache.manage(api, "owner", thread, "clear", row["confirm"])
            entry["version"] = "v2"
            with self.assertRaises(InferenceError):
                await cache.manage(api, "owner", thread, "clear", row["confirm"])
            self.assertTrue(all(len(call.args) == 4 for call in worker.await_args_list))
            worker.return_value = None
            result = await cache.manage(api, "owner", thread, "preview", "")
            self.assertNotIn("confirm", result)
            self.assertTrue(result["unavailable"])
            worker.side_effect = [dict(automatic=entry), dict(automatic=entry), dict(removed=90)]
            row = await cache.manage(api, "owner", thread, "preview", "")
            result = await cache.manage(api, "owner", thread, "clear", row["confirm"])
            self.assertEqual(worker.await_args.args[-1], "v2")
            self.assertEqual(result["removed_bytes"], 90)

    async def test_lost_removal_reply_only_checks_absence_and_never_retries(self):
        meter = Metering("fixture", b"d"*32, {"slot": ("worker", b"k"*32)})
        api = SimpleNamespace(store=None, meter=meter, cache_ports={"slot": 1234})
        thread = uuid4()
        rows = ([dict(worker_slot="slot", worker_group="worker", rate=1200)], False)
        entry = dict(automatic=dict(tokens=200, bytes=90, version="v1"))
        for after, incomplete in [({},False), (entry,True), (None,True)]:
            worker = AsyncMock(side_effect=[entry,entry,None,after])
            with patch.object(cache, "inventory", return_value=rows), patch.object(cache, "contact",worker):
                preview = await cache.manage(api, "owner", thread, "preview", "")
                result = await cache.manage(api, "owner", thread, "clear", preview["confirm"])
            self.assertEqual(result["incomplete"],incomplete)
            self.assertEqual(result["removed_bytes"],0 if incomplete else 90)
            self.assertEqual(result["rechecked"],0 if incomplete else 1)
            self.assertEqual([len(c.args) for c in worker.await_args_list], [4,4,5,4])
