"""Offline admission checks. No listeners, model, real accounts, rates or database."""
from contextlib import nullcontext
import asyncio
import json
import threading
import unittest
import uuid
from types import SimpleNamespace as NS
from unittest.mock import patch
from aiohttp import web
from multidict import CIMultiDict

from webos_inference.store import Store, InferenceError
from webos_inference import InferenceAPI, admission, chatlink, fleet_jobs, metering, placement

KEY = dict(owner="owner", id="key")
JOB = str(uuid.UUID(int=42))
DATA = dict(conversation=str(uuid.UUID(int=15)), body=dict(
    model="fixture", messages=[dict(role="user", content="synthetic")]))
REPLY = dict(model="fixture", choices=[dict(message=dict(role="assistant",content="ok"),
                                          finish_reason="stop")],
             usage=dict(prompt_tokens=3,completion_tokens=1))


class Content:
    def __init__(self, data):
        self.data = data

    async def iter_chunked(self, size):
        yield json.dumps(self.data).encode()


class Response:
    headers = {"x-litellm-model-id":"fake"}
    status = 200
    content = Content(REPLY)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def json(self):
        return dict(REPLY)


class Fixture(InferenceAPI):
    def __init__(self, phase=None):
        self.phase = phase
        self.arrived = threading.Event()
        self.gate = threading.Event()
        self.calls = []
        self.dispatches = 0
        self.state = None
        self.pending = set()
        self.fleet_tasks = {}
        self.tip_locks = {}
        self.tip_waiters = {}
        self.fleet_enabled = False
        self.worker_groups = {"fixture":{"deployments":["fake"]}}
        self.group_by_deployment = {}
        self.metered_models = {"fixture"}
        self.meter = NS(tariff="synthetic",binding=lambda *args:"mock")
        self.store = self
        self.request = NS(headers=CIMultiDict(), transport=NS(is_closing=lambda:False),
                          content_type="application/json",content_length=None,
                          content=Content(DATA["body"]), remote=None)
        self.row = dict(id=JOB, owner="owner", status="running", replay=False)
        self.order = dict(execution=None, terminal=None, receipt=None, settled_at=None,
                          worker_group="fixture", receipt_hash=b"proof")
        self.settlements = []

    async def key(self, request):
        return KEY

    def block(self, phase):
        if phase == self.phase:
            self.arrived.set()
            if not self.gate.wait(4):
                raise AssertionError("gate watchdog "+phase)

    def admit(self, *args, **kwargs):
        self.block("before")
        if self.phase == "admit-error":
            raise ValueError("no commit")
        if self.state:
            return dict(self.row, replay=True, status=self.state)
        self.state = "running"
        self.block("after")
        return self.row

    def execute(self, sql, args):
        # Real Metering.finish + reconcile, with only SQL effects substituted.
        if "SELECT r.id, r.owner FROM request" in sql:
            eligible=self.state in args[0] and self.order["terminal"] is None
            return NS(fetchall=lambda:[self.row] if eligible else [])
        if sql.startswith("SELECT status FROM request"):
            return NS(fetchone=lambda:dict(status=self.state))
        if sql.startswith("SELECT 1 FROM meter_order"):
            return NS(fetchone=lambda:True)
        if sql.startswith("SELECT id,owner,status"):
            return NS(fetchone=lambda:dict(self.row,status=self.state))
        if sql.startswith("SELECT * FROM meter_order"):
            return NS(fetchone=lambda:self.order.copy())
        if sql.startswith("UPDATE meter_order SET terminal"):
            self.order["terminal"] = self.order["terminal"] or args[0]
        elif sql.startswith("UPDATE request SET status"):
            self.state = args[0]
        elif sql.startswith("SELECT settle_meter"):
            self.settlements.append(args)
            self.state = args[1]
        elif sql.startswith("UPDATE meter_order SET settled_at"):
            self.order["settled_at"] = True
        else:
            raise AssertionError(sql)

    def finish(self, row, terminal):
        self.block("finish")
        self.calls.append(terminal)
        metering.Metering.finish(self, row["id"], terminal)

    def save_reply(self, row, result, length, usage):
        self.block("save")
        if self.phase == "save-error":
            raise ValueError("synthetic storage failure")
        self.state="generated"
        self.row.update(input_tokens=usage[0], output_tokens=usage[1],response=result)

    def report(self, outcome="stop", retired=False):
        self.order["receipt"]=dict(outcome=outcome,execution_retired=retired,
            counters=dict(zip(metering.COUNTERS,(0,0,0,3,1))))
        metering.Metering.reconcile(self, JOB)

    async def upstream(self,*args,**kwargs):
        self.dispatches+=1
        self.order["execution"]=JOB
        if self.phase in ("control","finish"):
            self.arrived.set()
            await asyncio.Event().wait()
        if self.phase=="worker-error":
            raise RuntimeError("synthetic worker failure")
        self.report()
        return Response(),"fixture"

    def run(self, public):
        if public:
            return self.chat(self.request)
        return chatlink.execute(self,KEY,JOB,DATA)


async def reached(f):
    if not await asyncio.to_thread(f.arrived.wait, 2):
        raise AssertionError("phase watchdog "+str(f.phase))


class Admission(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        for mock in (patch.object(placement,"record",lambda *a:None),
                     patch.object(chatlink,"receipt",lambda *a:[dict(status="completed",pending=False)])):
            mock.start()
            self.addCleanup(mock.stop)

    async def test_forced_handoffs(self):
        for public in (False,True):
            for phase in ("before","after","control"):
                for i in range(25):
                    f=Fixture(phase)
                    t=asyncio.create_task(f.run(public))
                    try:
                        await reached(f)
                        if phase=="control" and public:
                            # Public execution is shielded; disconnect its transport.
                            f.request.transport=None
                        else:
                            for _ in range(3):
                                t.cancel()
                                await asyncio.sleep(0)
                                if phase!="control":
                                    self.assertFalse(t.done())
                    finally:
                        f.gate.set()
                    with self.assertRaises(asyncio.CancelledError):
                        await asyncio.wait_for(t,3)
                    self.assertEqual(f.calls,["cancelled"])
                    if phase=="control":
                        self.assertIsNone(f.order["settled_at"])
                        f.report("cancelled")
                        f.report("cancelled")
                    self.assertEqual(f.state,"cancelled")
                    self.assertEqual(f.dispatches,int(phase=="control"))
                    self.assertEqual(len(f.settlements),f.dispatches)
                    self.assertTrue(f.order["settled_at"])

    async def test_cleanup_and_persistence_cannot_be_abandoned(self):
        for public in (False,True):
            for phase in ("finish","save"):
                f=Fixture(phase)
                work=f.generate(f.request,f.row,DATA["body"],False) if public else f.run(False)
                t=asyncio.create_task(work)
                try:
                    await reached(f)
                    if phase=="finish":
                        f.arrived.clear()
                        t.cancel()
                        await reached(f)
                    for _ in range(3):
                        t.cancel()
                        await asyncio.sleep(0)
                        self.assertFalse(t.done())
                finally:
                    f.gate.set()
                with self.assertRaises(asyncio.CancelledError):
                    await asyncio.wait_for(t,3)
                self.assertEqual(f.calls,["completed" if phase=="save" else "cancelled"])
                if phase=="finish":
                    f.report("interrupted",retired=True)
                    self.assertEqual(f.settlements[0][-5:],(0,)*5)
                self.assertTrue(f.order["settled_at"])
                self.assertEqual(len(f.settlements),1)

    async def test_worker_error_and_failure_after_grant(self):
        for public in (False, True):
            f=Fixture("worker-error")
            with self.assertRaises(RuntimeError):
                await f.run(public)
            self.assertEqual(f.calls,["failed"])
            self.assertIsNone(f.order["settled_at"])
            f.report("failed")
            f.report("failed")
            self.assertEqual(len(f.settlements),1)
            self.assertEqual(f.settlements[0][-5:],(0,)*5)
            self.assertTrue(f.order["settled_at"])

    async def test_replay_and_precommit_failure_never_finish(self):
        for public in (False,True):
            f=Fixture("admit-error")
            with self.assertRaises(ValueError):
                await f.run(public)
            self.assertEqual(f.calls,[])
            for state in ("running","generated","completed","cancelled","insufficient_cc"):
                f=Fixture("before")
                f.state=state
                t=asyncio.create_task(f.run(public))
                await reached(f)
                t.cancel()
                f.gate.set()
                with self.assertRaises(asyncio.CancelledError):
                    await asyncio.wait_for(t,3)
                self.assertEqual(f.calls,[])
                self.assertEqual(f.state,state)
                self.assertEqual(f.dispatches,0)

    async def test_duplicate_during_join_and_terminal_replay(self):
        for public in (False,True):
            f=Fixture("after")
            t=asyncio.create_task(f.run(public))
            await reached(f)
            t.cancel()
            await asyncio.sleep(0)
            try:
                if public:
                    self.assertEqual((await f.run(True)).status,409)
                else:
                    with self.assertRaises(web.HTTPConflict):
                        await f.run(False)
                self.assertFalse(f.calls)
            finally:
                f.gate.set()
            with self.assertRaises(asyncio.CancelledError):
                await t
            self.assertEqual(f.calls,["cancelled"])
            self.assertEqual(f.dispatches,0)
            f=Fixture()
            await f.run(public)
            await f.run(public)
            self.assertEqual(f.calls,["completed"])
            self.assertEqual(len(f.settlements),1)
            self.assertEqual(f.dispatches,1)
            if not public:
                f.row["response"]=dict(choices=[dict(message=dict(tool_calls=[{}]))])
                with self.assertRaises(web.HTTPConflict):
                    await f.run(False)

    async def test_shutdown_joins_outstanding_finalizer(self):
        f=Fixture("finish")
        owner=asyncio.create_task(f.run(False))
        await reached(f)
        f.arrived.clear()
        owner.cancel()
        await reached(f)
        shutdown=asyncio.create_task(admission.drain(owner))
        await asyncio.sleep(0)
        try:
            for _ in range(3):
                shutdown.cancel()
                await asyncio.sleep(0)
                self.assertFalse(owner.done())
                self.assertFalse(shutdown.done())
        finally:
            f.gate.set()
        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(shutdown,3)
        self.assertTrue(owner.done())
        self.assertEqual(f.calls,["cancelled"])
        f.report("cancelled")
        self.assertTrue(f.order["settled_at"])

    async def test_recover_after_restart_never_redispatches(self):
        for state in ("running","generated"):
            f=Fixture()
            f.transaction=lambda:nullcontext(f)
            f.has_meter_schema=lambda db:True
            f._finish=Store._finish.__get__(f)
            f.state=state
            if state=="generated":
                f.row.update(input_tokens=3,output_tokens=1)
                f.order.update(execution=JOB)
                f.report()
            self.assertEqual(Store.recover(f,startup=True),1)
            self.assertEqual(Store.recover(f,startup=True),0)
            self.assertEqual(f.state,"interrupted" if state=="running" else "completed")
            self.assertTrue(f.order["settled_at"])
            self.assertEqual(len(f.settlements),int(state=="generated"))
            self.assertEqual(f.dispatches,0)

    async def test_failed_save_and_disconnected_transport(self):
        for public in (False,True):
            f=Fixture("save-error")
            if public:
                self.assertGreaterEqual((await f.run(True)).status,500)
            else:
                with self.assertRaises(ValueError):
                    await f.run(False)
            self.assertEqual(f.calls,["failed"])
            self.assertEqual(f.settlements[0][-5:],(0,)*5)
            self.assertTrue(f.order["settled_at"])
        f=Fixture()
        f.request.transport=None
        with self.assertRaises(ConnectionResetError):
            await f.run(True)
        self.assertEqual(f.dispatches,0)
        self.assertEqual(f.state,"cancelled")

if __name__=="__main__":
    unittest.main()
