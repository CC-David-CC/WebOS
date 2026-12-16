"""No DB, network or worker required."""
import asyncio
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from webos_inference import drain


class Drain(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.api = SimpleNamespace(pending=set(), fleet_tasks={}, active_copies=set(), store=None)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name).resolve()
        self.gate = drain.Gate(self.api, self.path)

    async def test_unsafe_directory_or_file(self):
        self.path.chmod(0o755)
        with self.assertRaises(RuntimeError):
            await anext(self.gate.owner(None))
        self.path.chmod(0o700)
        link = self.path / "link"
        link.symlink_to(self.path)
        with self.assertRaises(RuntimeError):
            await anext(drain.Gate(self.api, link).owner(None))
        owner = self.gate.owner(None)
        await anext(owner)
        try:
            path = self.path / "drain.sock"
            path.write_text("preserve")
            with self.assertRaises(RuntimeError):
                await anext(self.gate.control(None))
            self.assertEqual(path.read_text(), "preserve")
        finally:
            await owner.aclose()

    async def test_stale_resume_and_shutdown(self):
        old = self.gate.epoch
        self.assertTrue((await self.gate.command("drain " + old))["paused"])
        self.assertIn("error", await self.gate.command("resume " + old))
        await self.gate.shutdown(None)
        self.assertIn("error", await self.gate.command("resume " + self.gate.epoch))

    async def test_overlapping_database_and_work(self):
        for kind in ("handler", "background", "epoch"):
            entered, release = asyncio.Event(), threading.Event()
            loop = asyncio.get_running_loop()

            def snapshot(_):
                loop.call_soon_threadsafe(entered.set)
                if not release.wait(3):
                    raise AssertionError("watchdog")
                return dict(unsettled=False)

            with patch.object(drain, "outstanding", snapshot):
                if kind == "background":
                    self.api.pending.add("pending")
                task = asyncio.create_task(self.gate.command("status"))
                try:
                    await asyncio.wait_for(entered.wait(), 2)
                    if kind == "handler":
                        with self.gate.work():
                            pass
                    elif kind == "epoch":
                        await self.gate.command("drain " + self.gate.epoch)
                    else:
                        self.api.pending.clear()
                finally:
                    release.set()
                self.assertFalse((await task)["idle"])
                self.assertTrue((await self.gate.command("status"))["idle"])

    async def test_outstanding_evidence(self):
        for flag in ("requests", "unsettled", "transfers", "waiting_jobs"):
            with patch.object(drain, "outstanding", return_value={flag: True}):
                self.assertFalse((await self.gate.command("status"))["idle"])
