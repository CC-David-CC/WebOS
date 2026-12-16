"""Cancellation landing between fleet admission and dispatch. No external dependencies."""
import asyncio
from contextlib import ExitStack
from unittest.mock import patch
import unittest
import uuid

from webos_inference import fleet_jobs, admission
from test_admission import Fixture, KEY, JOB, reached


class Handoff(unittest.IsolatedAsyncioTestCase):
    async def test_cancel_job_while_returning_committed_row(self):
        for phase in ("after", "before", "control"):
            f = Fixture(phase)
            parent, job = uuid.uuid4(), uuid.UUID(JOB)
            f.request.headers.update({"X-WebOS-QCodex-Thread":JOB,
                                      "X-WebOS-QCodex-Fork-Parent":str(parent),
                                      "X-WebOS-QCodex-Turn":str(uuid.uuid4())})
            f.fleet_enabled = True
            selected = asyncio.Event()
            loop = asyncio.get_running_loop()
            release_calls = []
            snapshot = {"pin":"synthetic"}

            def select(*args):
                loop.call_soon_threadsafe(selected.set)
                return dict(job=job, parent=parent, kind='gpu', target='fixture', snapshot=snapshot,
                            expired=False, cancelled=False, request_id=JOB if f.state else None)

            async def release(api,key,job,snapshot,cancel=False):
                if cancel and f.state:
                    return False
                release_calls.append((job,snapshot))
                return True

            with ExitStack() as stack:
                stack.enter_context(patch.object(fleet_jobs,'select',select))
                stack.enter_context(patch.object(fleet_jobs,'release',release))
                stack.enter_context(patch.object(fleet_jobs,'receipt',lambda *args:f.state))
                owner=asyncio.create_task(f.run(True))
                try:
                    await reached(f)
                    selected.clear()
                    command=dict(action="cancel-job",thread=str(parent),job=JOB)
                    cancel=asyncio.create_task(fleet_jobs.command(f,KEY,command))
                    await asyncio.wait_for(selected.wait(),2)
                    for _ in range(100):
                        if cancel.done() or any(t.cancelling() for t in f.fleet_tasks.values()):
                            break
                        await asyncio.sleep(.001)
                finally:
                    f.gate.set()
                reported=await asyncio.wait_for(cancel,3)
                await asyncio.gather(owner,return_exceptions=True)
                if phase=="control":
                    f.report("cancelled")
                if phase!="control":
                    self.assertEqual(reported,"cancelled",phase)
                self.assertEqual(await fleet_jobs.command(f,KEY,command),"cancelled")
                self.assertEqual(f.dispatches,int(phase=="control"),phase)
                self.assertEqual(f.calls,["cancelled"],phase)
                self.assertEqual(f.state,"cancelled",phase)
                self.assertTrue(f.order["settled_at"])
                self.assertEqual(release_calls,[(job,snapshot)])
                self.assertEqual(f.fleet_tasks,{})
                self.assertEqual(f.pending,set())

    async def test_shutdown_before_first_pending_instruction(self):
        f=Fixture()
        class Shutdown(set):
            def add(self, task):
                super().add(task)
                task.cancel()
        f.pending=Shutdown()
        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(f.run(True),2)
        self.assertEqual(f.dispatches,0)
        self.assertNotEqual(f.state,"running")
        self.assertEqual(f.calls,[] if f.state is None else ["cancelled"])
        self.assertFalse(f.pending)

    async def test_public_admission_failed_during_cancel(self):
        f=Fixture("before")
        attempts=[]
        def rollback(*args,**kwargs):
            attempts.append(1)
            f.block("before")
            raise ValueError("authoritative failure")
        f.admit=rollback
        owner=asyncio.create_task(f.run(True))
        await reached(f)
        owner.cancel()
        await asyncio.sleep(0)
        owner.cancel()
        f.gate.set()
        with self.assertRaisesRegex(ValueError,"authoritative failure"):
            await asyncio.wait_for(owner,3)
        self.assertEqual(attempts,[1])
        self.assertEqual(f.dispatches,0)
        self.assertEqual(f.calls,[])
        self.assertFalse(f.pending)
