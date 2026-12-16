"""Run with the local QA cluster via the commands in LANES.md."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import multiprocessing
import os
from pathlib import Path
import unittest
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from webos_inference.lane_queue import Busy, Conflict, Fenced, Missing, Queue, Scope, choose

ROOT = Path(__file__).resolve().parents[1]
SOCKET = Path(os.environ['LAB']).resolve()/'socket' if os.environ.get('LAB') else None


def tag(value):
    return sha256(str(value).encode()).digest()  # Synthetic fixtures only


A, B = Scope(tag(1), tag(2)), Scope(tag(3), tag(4))
OTHER = Scope(A.owner, B.session)
BODY = tag("fixture")


def connect(name, auto=False):
    return psycopg.connect(dbname=name, host=str(SOCKET), port=55433, row_factory=dict_row,
                           autocommit=auto, connect_timeout=3,
                           options="-c search_path=webos_inference,pg_catalog "
                                   "-c lock_timeout=3000 -c statement_timeout=5000")


@contextmanager
def database():
    if not __debug__ or SOCKET is None or os.getenv("PGHOST") != str(SOCKET) or os.getenv("PGPORT") != "55433":
        raise RuntimeError("isolated local QA socket required")
    for name in list(os.environ):
        if name.startswith("PG"):
            del os.environ[name]
    name = "webos_qa_lane_" + uuid4().hex
    with connect("postgres", True) as admin:
        assert admin.execute("SELECT inet_server_addr() IS NULL AS ok").fetchone()["ok"]
        admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(name)))
        try:
            with connect(name, True) as db:
                db.execute("CREATE SCHEMA webos_inference")
                db.execute((ROOT/"011_lane_queue.sql").read_text())
            yield name
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


def worker(name, barrier, epoch, action, arg):
    q = Queue()
    with connect(name) as db:
        barrier.wait(timeout=10)
        if action == "cancel":
            return q.cancel(db, A, arg).state
        if action == "start":
            return q.start(db, arg, epoch, uuid4(), timeout_s=90)
        if action == "grant":
            return q.authorize(db, arg)
        if action == "finish":
            return q.finish(db, arg, epoch, "done")
        try:
            return q.enqueue(db, A, tag(arg), BODY, ["mp1","mp2"], epoch=epoch,
                             public=action=="public")
        except Busy:
            return None


@unittest.skipUnless(SOCKET is not None and os.getenv("PGHOST")==str(SOCKET) and os.getenv("PGPORT")=="55433",
                     "isolated QA cluster required")
class TestQueue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = database()
        cls.name = cls.fixture.__enter__()
        cls.addClassCleanup(cls.fixture.__exit__, None, None, None)

    def setUp(self):
        self.db = connect(self.name)
        self.addCleanup(self.db.close)
        self.db.execute("TRUNCATE lane_ticket,lane_epoch")
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.q = Queue(lambda: self.now)
        self.epoch = uuid4()
        self.q.register(self.db, self.epoch)
        self.db.commit()

    def add(self, turn, scope=A, lanes=("a",), **kw):
        return self.q.enqueue(self.db, scope, tag(turn), BODY, lanes,
                              epoch=kw.pop("epoch", self.epoch), **kw)

    def advance(self, seconds):
        self.q.heartbeat(self.db, self.epoch)
        while seconds > 20:
            self.now += timedelta(seconds=20)
            self.q.heartbeat(self.db, self.epoch)
            seconds -= 20
        self.now += timedelta(seconds=seconds)

    def dispatch(self, t):
        self.assertTrue(self.q.claim(self.db, t.id, self.epoch))
        request = uuid4()
        self.assertTrue(self.q.start(self.db, t.id, self.epoch, request, timeout_s=50))
        return request

    def test_fifo_auto_and_public(self):
        db, q = self.db, self.q
        self.assertRaises(Busy, choose, {})
        self.assertEqual(choose({"a":(0,3),"b":(0,2)}), "b")
        both = ["a","b"]
        a = self.add(1, lanes=both, public=True)
        self.assertEqual(a.position, 0)
        self.assertEqual(a.lane, "a")
        self.assertRaises(Busy, self.add, 2, public=True)
        b = self.add(2, B, both)
        self.assertEqual(b.lane, "b")
        self.assertRaises(Busy, self.add, 3, lanes=both, affinity="c")
        c = self.add(3, lanes=both, affinity="a")
        self.assertEqual(c.lane, "a")
        self.assertEqual(self.add(4, lanes=both).lane, "b")
        d = self.add(5)
        self.assertEqual((c.position, d.position), (1, 2))
        self.assertRaises(Busy, self.add, 6)
        self.assertFalse(q.claim(db, d.id, self.epoch))
        self.assertEqual(q.cancel(db, A, c.id).state,"cancelled")
        self.assertEqual(q.status(db, A, d.id).position,1)
        request = self.dispatch(a)
        self.assertEqual(q.cancel(db, A, a.id).state,"dispatched")
        self.assertTrue(q.authorize(db, request))
        self.assertTrue(q.finish(db, a.id, self.epoch,"done"))
        self.assertRaises(Busy, self.add, 7, public=True)
        self.assertTrue(q.claim(db, d.id, self.epoch))
        self.assertFalse(q.claim(db, d.id, self.epoch))
        self.assertEqual(q.cancel(db, A, d.id).state,"cancelled")
        self.assertFalse(q.start(db, d.id, self.epoch, uuid4(), timeout_s=20))

    def test_identity(self):
        db, q = self.db, self.q
        t = self.add(1)
        self.advance(205)
        replay = self.add(1, lanes=[])
        self.assertTrue(replay.duplicate)
        self.assertEqual(replay.deadline, t.deadline)
        self.assertEqual(q.by_turn(db, A, tag(1)).id, t.id)
        for scope in [B,OTHER]:
            self.assertRaises(Missing, q.status, db, scope, t.id)
            self.assertRaises(Missing, q.cancel, db, scope, t.id)
            self.assertRaises(Missing, q.by_turn, db, scope, tag(1))
        self.assertRaises(Missing, self.add, 1, OTHER)
        self.assertRaises(Conflict, q.enqueue, db, A, tag(1), tag("changed"), ["a"], epoch=self.epoch)
        self.assertNotEqual(self.add(1, B).id, t.id)
        self.assertRaises(ValueError, self.add, 4, lanes=["http://worker"])
        self.assertRaises(ValueError, Scope, b"plaintext", tag(2))

    def test_deadlines(self):
        db, q = self.db, self.q
        on_time, late, waiting = [self.add(i, lanes=[str(i)]) for i in range(3)]
        self.advance(599.9)
        self.assertTrue(q.authorize(db, self.dispatch(on_time)))
        req = self.dispatch(late)
        self.assertTrue(q.claim(db, waiting.id, self.epoch))
        self.advance(0.1)
        self.assertFalse(q.start(db, waiting.id, self.epoch, uuid4(), timeout_s=50))
        self.assertFalse(q.authorize(db, req))
        self.assertEqual(self.add(2).state, "expired")
        self.assertEqual(q.status(db, A, on_time.id).state, "running")
        self.assertEqual(q.recover(db), [(late.id, req)])
        self.assertTrue(q.reconcile(db, late.id, req, "expired"))
        self.advance(49.9)
        self.assertEqual(q.status(db, A, on_time.id).state, "unknown")

    def test_deadline_during_grant(self):
        first, second = self.add(1), self.add(2, lanes=["b"])
        self.advance(599.9)
        req = self.dispatch(first)
        self.assertTrue(self.q.claim(self.db, second.id, self.epoch))
        for action, args in [("authorize", (req,)), ("start", (second.id, self.epoch, uuid4()))]:
            moments = iter((self.now, first.deadline))
            gate = Queue(lambda: next(moments))
            kw = {"timeout_s": 5} if action == "start" else {}
            self.assertFalse(getattr(gate, action)(self.db, *args, **kw))
        self.advance(0.1)
        self.assertEqual(self.q.recover(self.db), [(first.id, req)])
        self.assertEqual(self.q.status(self.db, A, second.id).state, "expired")

    def test_cross_process_loss(self):
        db, q = self.db, self.q
        stale = uuid4()
        q.register(db, stale)
        stale_head = self.add(1, epoch=stale)
        mine = self.add(2)
        self.assertTrue(q.claim(db, stale_head.id, stale))
        self.advance(30)
        self.assertTrue(q.claim(db, mine.id, self.epoch))
        self.assertFalse(q.start(db, stale_head.id, stale, uuid4(), timeout_s=60))
        self.assertEqual(q.status(db, A, stale_head.id).state, "abandoned")

    def test_public_no_lock_wait(self):
        db = self.db
        self.add(3)
        with connect(self.name) as other:
            other.execute("SET LOCAL lock_timeout='100ms'")
            self.assertRaises(Busy, self.q.enqueue, other, A, tag(1), BODY,
                              ["a"], epoch=self.epoch, public=True)
            self.assertRaises(Busy, self.q.enqueue, other, A, tag(3), BODY,
                              ["b"], epoch=self.epoch, public=True)
            independent = self.q.enqueue(other, B, tag(42), BODY, ["b"],
                                         epoch=self.epoch, public=True)
            self.assertEqual(independent.position, 0)
        db.rollback()

    def test_recovery(self):
        db, q, old = self.db, self.q, self.epoch
        first, second = self.add(1), self.add(2)
        req = self.dispatch(first)
        self.assertTrue(q.authorize(db, req))
        self.now += timedelta(seconds=30)
        self.assertRaises(Fenced, q.heartbeat, db, old)
        self.assertRaises(Fenced, q.register, db, old)
        self.assertEqual(q.recover(db), [(first.id, req)])
        self.epoch = uuid4()
        q.register(db, self.epoch)
        self.assertEqual(self.add(2).state,"abandoned")
        self.assertRaises(Busy, self.add, 3)
        self.assertFalse(q.finish(db, first.id, old, "failed"))
        self.assertFalse(q.reconcile(db, first.id, uuid4(), "done"))
        self.assertTrue(q.reconcile(db, first.id, req, "done"))
        self.assertFalse(q.reconcile(db, first.id, req, "done"))
        new = self.add(3)
        self.assertFalse(q.claim(db, new.id, old))
        q.shutdown(db, self.epoch)
        self.assertEqual(q.status(db,A,new.id).state,"abandoned")

    def test_public_retry_and_rollback(self):
        db, q = self.db, self.q
        first = self.add(1, public=True)
        self.dispatch(first)
        self.assertTrue(q.finish(db, first.id, self.epoch,"tier_busy"))
        self.advance(10)
        retry = self.add(1, public=True)
        self.assertNotEqual(retry.id, first.id)
        self.assertEqual(retry.deadline, first.deadline)
        db.commit()
        request = self.dispatch(retry)
        db.rollback()
        self.assertFalse(q.authorize(db, request))
        self.assertEqual(q.status(db,A,retry.id).state,"waiting")

    def test_multiprocess(self):
        db, q = self.db, Queue()
        epoch = uuid4()
        q.register(db, epoch)
        db.commit()
        ctx = multiprocessing.get_context("spawn")
        with ctx.Manager() as manager, ProcessPoolExecutor(8, mp_context=ctx) as pool:
            def race(actions):
                barrier = manager.Barrier(len(actions))
                futures = [pool.submit(worker,self.name,barrier,epoch,act,arg) for act,arg in actions]
                return [f.result(timeout=15) for f in futures]
            dup = race([("enqueue",1)]*8)
            self.assertEqual(len({r.id for r in dup}),1)
            self.assertEqual(sum(not r.duplicate for r in dup),1)
            tickets = [dup[0]]+[r for r in race([("enqueue",i) for i in range(2,10)]) if r]
            self.assertEqual(sorted((t.lane,t.position) for t in tickets),
                             [(lane,i) for lane in ["mp1","mp2"] for i in range(3)])
            self.assertEqual(race([("public",99)]), [None])
            x,y = [r.id for r in tickets if r.position==0]
            for id in (x,y):
                self.assertTrue(q.claim(db,id,epoch))
            db.commit()
            started, state = race([("start",x), ("cancel",x)])
            self.assertEqual(state,"dispatched" if started else "cancelled")
            req = uuid4()
            self.assertTrue(q.start(db,y,epoch,req,timeout_s=100))
            db.commit()
            self.assertEqual(sum(race([("grant",req)]*8)),1)
            self.assertEqual(sum(race([("finish",y)]*8)),1)

    def test_reverse_guard(self):
        db = self.db
        down = (ROOT/"011_lane_queue.down.sql").read_text()
        t = self.add(1)
        db.commit()
        db.autocommit = True
        self.assertRaises(ValueError, self.q.recover, db)
        self.assertRaises(psycopg.errors.RaiseException, db.execute, down)
        db.rollback()
        with db.transaction():
            self.q.cancel(db,A,t.id)
        db.execute(down)
        db.execute((ROOT/"011_lane_queue.sql").read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
