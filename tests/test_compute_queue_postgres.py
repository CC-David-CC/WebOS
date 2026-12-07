"""Exercise the PostgreSQL queue and the actual Ledger roles on a disposable database clone."""

import concurrent.futures
from contextlib import contextmanager
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import threading
import time
import unittest
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from webos_compute.jobs import ComputeUnavailable, QueueUnavailable
from webos_storage.policy import Denied
from webos_storage.transfers import AllowanceExceeded


@unittest.skipUnless(os.getenv('WEBOS_TEST_COMPUTE_QUEUE_DATABASE'), 'requires a disposable PostgreSQL clone')
class QueuePostgresTest(unittest.TestCase):
    def connect(self):
        return self.psycopg.connect(dbname=self.database)

    def test_queue_restart_and_scope(self):
        import psycopg
        from webos_compute.postgres import PostgresJobs
        from webos_ledger import InsufficientCredits, RetiredAccount

        self.database = os.environ['WEBOS_TEST_COMPUTE_QUEUE_DATABASE']
        self.assertTrue(self.database.startswith('webos_qa_compute_queue'))
        self.psycopg = psycopg
        with self.connect() as db:
            binding = db.execute('SELECT current_database(),inet_server_addr(),inet_server_port()').fetchone()
            owner, outsider = [row[0] for row in db.execute("""
                SELECT subject FROM webos_identity.account
                WHERE username LIKE 'qa%' AND length(subject)>5 AND NOT disabled
                AND (webos_ledger.compute_available(subject))::bigint >= 10
                ORDER BY username LIMIT 2
            """).fetchall()]
            with db.transaction():
                db.execute('SET LOCAL ROLE webos_qa_compute_queue_role')
                self.assertEqual(db.execute("SELECT has_table_privilege('webos_compute.request','SELECT'),"
                                            "has_table_privilege('webos_compute.payment','INSERT'),"
                                            "has_schema_privilege('webos_ledger','USAGE')").fetchone(),
                                 (False, False, False))

        test = self

        class ScopedQueue(PostgresJobs):
            def _connect(self):
                db = test.connect()
                db.execute('SET ROLE webos_qa_compute_queue_role')
                return db

        class Ledger:
            database = binding

            @contextmanager
            def connect(self):
                with test.connect() as db:
                    db.execute('SET LOCAL ROLE webos_live_compute_credit')
                    yield db

            def statement(self, subject, limit=1):
                with self.connect() as db:
                    return {'available': db.execute('SELECT webos_ledger.compute_available(%s)', (subject,)).fetchone()[0]}

            def charge(self, action, reference, subject, amount=None, description=None):
                try:
                    with self.connect() as db:
                        return db.execute('SELECT webos_ledger.compute_charge(%s,%s,%s,%s,%s)',
                                          (action, reference[4:], subject, amount, description)).fetchone()[0]
                except psycopg.Error as exc:
                    if exc.sqlstate in ('P4803', 'P4804'):
                        raise {'P4803': InsufficientCredits, 'P4804': RetiredAccount}[exc.sqlstate](str(exc)) from exc
                    raise

            def reserve(self, *args):
                return self.charge('reserve', *args)

            def settle(self, *args):
                return self.charge('settle', *args)

            def release(self, *args):
                return self.charge('release', *args)

        ledger = Ledger()
        balance = int(ledger.statement(owner)['available'])
        request = str(uuid4())
        calls = []

        def render(payload):
            calls.append(payload)
            if payload == 'known failure':
                raise RuntimeError('fictional worker failed')
            return {'text': 'synthetic answer'}

        class InterruptedReserve(Ledger):
            def reserve(self, *args):
                super().reserve(*args)
                raise OSError('hold committed before queue acknowledgment')

        class InterruptedSettle(Ledger):
            def settle(self, *args):
                super().settle(*args)
                raise OSError('charge committed before queue acknowledgment')

        def stop(jobs):
            jobs.close()
            jobs.thread.join(8)
            self.assertFalse(jobs.thread.is_alive())

        def wait(jobs, subject, job, state):
            until = time.monotonic()+8
            while True:
                result = jobs.status(subject, job)
                if result['state'] == state:
                    return result
                self.assertLess(time.monotonic(), until, result)
                time.sleep(.025)

        with TemporaryDirectory() as state:
            def queue(credit=ledger, billing='paused', worker=render):
                return ScopedQueue(state, worker, service='socket-test', ledger=credit, billing=billing)

            owners = (owner, outsider)
            chat_ids = [str(uuid4()) for _ in owners]
            initial = [int(ledger.statement(who)['available']) for who in owners]
            started = [threading.Event() for _ in owners]
            release = threading.Event()
            chat_calls = []

            def chat(index):
                chat_calls.append(index)
                started[index].set()
                if not release.wait(15):
                    raise RuntimeError('Concurrent chat test timed out')
                return {'text': 'chat reply'}

            chats = ScopedQueue(state, service='socket-test', ledger=ledger,
                                billing='paused', chat_render=chat)
            try:
                for index, (who, job) in enumerate(zip(owners, chat_ids)):
                    chats.submit(who, index, request_id=job, kind='ai-chat')
                self.assertTrue(all(event.wait(8) for event in started))
                self.assertEqual(chats.counts()['running'], 2)
                self.assertEqual({chats._claim(slot)[0] for slot in (0, 1)}, set(chat_ids))
                self.assertEqual(chats.submit(owner, 0, request_id=chat_ids[0], kind='ai-chat')['state'],
                                 'running')
                with self.assertRaises(AllowanceExceeded):
                    chats.submit(owner, 0, request_id=str(uuid4()), kind='ai-chat')
                release.set()
                for who, job, before in zip(owners, chat_ids, initial):
                    result = wait(chats, who, job, 'done')
                    self.assertEqual(result['payment'], 'charged')
                    self.assertEqual(int(ledger.statement(who)['available']), before-1)
                self.assertCountEqual(chat_calls, [0, 1])
            finally:
                release.set()
                stop(chats)
            balance = int(ledger.statement(owner)['available'])

            first = queue(InterruptedReserve(), billing='enabled')
            try:
                with self.assertRaises(OSError):
                    first.submit(owner, 'dispatch', request_id=request)
                self.assertEqual(first.status(owner, request)['state'], 'reserving')
                self.assertEqual(int(ledger.statement(owner)['available']), balance-1)
                self.assertEqual(calls, [])
                with self.assertRaises(Denied):
                    first.status(outsider, request)
                with self.assertRaises(Denied):
                    first.submit(outsider, 'dispatch', request_id=request)
            finally:
                stop(first)

            second = queue(InterruptedSettle())
            try:
                until = time.monotonic()+8
                while len(calls) == 0 or second.status(owner, request)['state'] != 'settling':
                    self.assertLess(time.monotonic(), until)
                    time.sleep(.025)
            finally:
                stop(second)

            latest = queue(billing='enabled')
            hold_worker = threading.Event()
            started = threading.Event()
            try:
                self.assertEqual(wait(latest, owner, request, 'done')['payment'], 'charged')
                self.assertEqual(latest.status(owner, request)['text'], 'synthetic answer')
                self.assertEqual(calls, ['dispatch'])
                self.assertEqual(int(ledger.statement(owner)['available']), balance-1)
                with self.assertRaises(Denied):
                    latest.submit(owner, 'different', request_id=request)
                self.assertEqual(latest.submit(owner, 'dispatch', request_id=request)['state'], 'done')

                failed = str(uuid4())
                latest.submit(owner, 'known failure', request_id=failed)
                self.assertEqual(wait(latest, owner, failed, 'failed')['payment'], 'released')
                self.assertEqual(int(ledger.statement(owner)['available']), balance-1)

                def interrupted_worker(payload):
                    started.set()
                    self.assertTrue(hold_worker.wait(8))
                    return {'text': 'late result'}

                latest.routes['image'] = (interrupted_worker, 'fictional worker')
                simultaneous = [str(uuid4()) for _ in range(2)]
                def submit(job):
                    try:
                        return latest.submit(owner, 'interrupted work', request_id=job)['job']
                    except AllowanceExceeded:
                        return None

                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                    [running] = [result for result in pool.map(submit, simultaneous) if result]
                self.assertTrue(started.wait(5))
                replacement = queue()
                try:
                    self.assertEqual(wait(replacement, owner, running, 'uncertain')['payment'], 'held')
                    self.assertEqual(replacement.counts()['uncertain'], 1)
                    with self.assertRaises(ComputeUnavailable):
                        replacement.submit(outsider, 'paused request', request_id=str(uuid4()))
                    with self.assertRaises(QueueUnavailable):
                        latest._claim()
                    self.assertFalse((Path(state) / 'compute-jobs.sqlite3').exists())
                    with self.connect() as db:
                        db.execute("UPDATE webos_compute.execution SET finished_at=clock_timestamp()-interval '11 minutes' WHERE id=%s", (request,))
                    replacement._claim()
                    self.assertEqual(replacement.status(owner, request),
                                     {'job':request,'state':'done','payment':'charged','resultExpired':True})
                finally:
                    stop(replacement)
            finally:
                hold_worker.set()
                stop(latest)


if __name__ == '__main__':
    unittest.main()
