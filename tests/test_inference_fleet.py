import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from webos_inference import catalog, continuations, fleet_jobs
from webos_inference.store import InferenceError


class TestFleet(unittest.IsolatedAsyncioTestCase):
    def test_dynamic_cpu(self):
        key = {"owner": "alice"}
        name = "qwen4-lab-1-cpu"
        group = {"deployments": ["private"], "hardware": "New CPU"}
        api = SimpleNamespace(
            worker_groups={name: group},
            transfer_profiles={name: "cuda"},
            transfer_owners={"pilot"},
            cache_ports={},
            fleet_enabled=True,
        )
        result = catalog.describe(api, key, name, group, {name: {"input": 20}})
        self.assertNotIn("private", str(result))
        info = result["webos"]
        self.assertEqual(
            (info["source"], info["host"], info["max_output_tokens"]), ("qwen4-lab-1-gpu", "lab-1", 128)
        )
        self.assertFalse(info["transfer"])
        self.assertTrue(info["jobs"])
        group["maintenance"] = True
        self.assertEqual(catalog.describe(api, key, name, group, {})["webos"]["slots"], 0)

    async def test_anchor_stays_fixed(self):
        job = {"snapshot": {"quote": {"turn": "old"}, "slot": "first", "version": "one"}}
        with patch.object(continuations, "quote", new=AsyncMock()) as live:
            selected = await continuations.selected(None, None, None, {}, job)
            self.assertEqual(selected, ({"turn": "old"}, "first", "one"))
            live.assert_not_called()

    async def test_exclusive_claims(self):
        parent = uuid4()
        api = SimpleNamespace(fleet_enabled=True, store=None)
        job = dict(
            parent=parent, target="fake", cancelled=False, expired=False, request_id=None, kind="cpu"
        )
        for change in (
            dict(expired=True),
            dict(cancelled=True),
            dict(request_id=uuid4()),
            dict(parent=uuid4()),
            dict(target="other"),
            dict(kind="btw"),
        ):
            with patch.object(fleet_jobs, "select", return_value=dict(job, **change)):
                with self.assertRaises(InferenceError):
                    await fleet_jobs.binding(api, {}, uuid4(), parent, {"model": "fake"}, False)

    async def test_resuming_needs_a_new_turn(self):
        api = SimpleNamespace(fleet_enabled=True, store=None)
        thread, parent, turn = uuid4(), uuid4(), uuid4()
        job = dict(
            kind="cpu",
            parent=parent,
            request_id=uuid4(),
            outcome="completed",
            sent_turn=turn,
            target="cpu",
            cancelled=False,
            expired=False,
        )
        with patch.object(fleet_jobs, "select", return_value=job):
            with self.assertRaises(InferenceError):
                await fleet_jobs.binding(api, {}, thread, parent, {"model": "cpu"}, False, turn)
            self.assertIsNone(
                await fleet_jobs.binding(api, {}, thread, parent, {"model": "cpu"}, False, uuid4())
            )

    async def test_disconnect_and_replay(self):
        from aiohttp import web

        api = SimpleNamespace(
            fleet_tasks={},
            generate=AsyncMock(return_value=web.json_response({"ok": True})),
            replay=AsyncMock(return_value="sse"),
        )
        data = {"stream": True, "stream_options": {"include_usage": True}}
        job = dict(snapshot={}, job=uuid4())
        fleet_jobs.collect_reply(job, data)
        self.assertEqual(data, {"stream": False})
        row = {}
        with patch.object(fleet_jobs, "release", new=AsyncMock()) as release:
            self.assertEqual(
                await fleet_jobs.run(api, None, {"id": uuid4()}, job, row, data, True), "sse"
            )
            release.assert_awaited_once()
        self.assertTrue(row["_fleet"])
        self.assertFalse(api.fleet_tasks)
        self.assertEqual(api.replay.await_args.args[1]["response"], {"ok": True})

    async def test_protected_branch_after_main_turn_advanced(self):
        from unittest.mock import Mock

        api = SimpleNamespace(meter=Mock())
        parent, child, anchor = uuid4(), uuid4(), str(uuid4())
        api.meter.cache_scope.return_value = "d" * 64
        target = "qwen4-lab-cpu"
        saved = dict(turn=anchor, model=target, saved_tokens=30000)
        job = dict(kind="cpu", snapshot=dict(quote=saved, slot="import/abc", version="old"))
        body = dict(
            model=target,
            tools=[{}],
            messages=[
                dict(role="assistant", content="Old result"),
                dict(role="system", content="<side_conversation>"),
                dict(
                    role="user", content="Side conversation boundary.\n" + continuations.BRANCH + anchor
                ),
                dict(role="user", content="What was that result?"),
            ],
        )
        with patch.object(
            continuations, "quote", new=AsyncMock(side_effect=AssertionError("Read latest"))
        ):
            await continuations.prepare(api, "account", child, parent, None, body, job)
        self.assertEqual(body["pcc_branch"], dict(tokens=30000, version="old", side=1))
        self.assertNotIn("tools", body)
        self.assertEqual(body["max_tokens"], 128)
        api.meter.cache_scope.assert_called_once_with("account", parent, "import/abc")
        with self.assertRaises(InferenceError):
            await continuations.prepare(
                api, "account", child, parent, None, dict(model=target, messages=[]), job
            )
