import concurrent.futures
import json
import os
import sqlite3
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
import unittest
import uuid

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from webos_compute.jobs import Jobs
from webos_storage.policy import Denied
from webos_storage.transfers import AllowanceExceeded


class QueueTest(unittest.TestCase):
    def wait_for(self, jobs, subject, request, state):
        deadline = time.monotonic() + 8
        while True:
            result = jobs.status(subject, request)
            if result['state'] == state:
                return result
            self.assertLess(time.monotonic(), deadline, result)
            time.sleep(.01)

    def test_paid_admission_settlement_rejection_and_uncertainty(self):
        from webos_ledger import Ledger

        with TemporaryDirectory() as folder:
            treasury = 'user:' + str(uuid.uuid4())
            user = 'user:' + str(uuid.uuid4())
            ledger = Ledger(Path(folder) / 'ledger', create=True)
            ledger.initialize(treasury)
            ledger.grant(treasury, 'test', user, 1)
            calls = []

            def render(payload):
                calls.append(payload)
                if payload == 'lost worker':
                    raise ConnectionError()
                if payload == 'confirmed failure':
                    raise RuntimeError()
                return {'text': 'answer'}

            jobs = Jobs(folder, render, text_render=render, ledger=ledger, billing='enabled')
            try:
                requests = [str(uuid.uuid4()) for _ in range(2)]
                gate = threading.Barrier(2)
                def submit(request):
                    gate.wait(timeout=5)
                    try:
                        return jobs.submit(user, 'text', request_id=request, kind='llm')['job']
                    except AllowanceExceeded:
                        return None
                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                    accepted = [value for value in pool.map(submit, requests) if value]
                charged = [request for request in accepted if self.wait_for(
                    jobs, user, request, 'done' if jobs.status(user, request).get('payment') != 'declined' else 'failed'
                )['payment'] == 'charged']
                self.assertEqual(len(charged), 1)
                first = charged[0]
                self.assertEqual(jobs.submit(user, 'text', request_id=first, kind='llm')['payment'], 'charged')
                self.assertEqual(calls, ['text'])
                self.assertEqual(ledger.statement(user)['available'], '0')
                retry = str(uuid.uuid4())
                self.assertEqual(jobs.submit(user, 'nothing', request_id=retry)['payment'], 'declined')
                self.assertNotIn('nothing', calls)

                ledger.grant(treasury, 'top-up', user, 1)
                failed = str(uuid.uuid4())
                jobs.submit(user, 'confirmed failure', request_id=failed)
                self.assertEqual(self.wait_for(jobs, user, failed, 'failed')['payment'], 'released')
                self.assertEqual(ledger.statement(user)['available'], '1')
                uncertain = str(uuid.uuid4())
                jobs.submit(user, 'lost worker', request_id=uncertain)
                self.assertEqual(self.wait_for(jobs, user, uncertain, 'uncertain')['payment'], 'held')
                self.assertEqual(ledger.statement(user)['held'], '1')
            finally:
                jobs.close()
                jobs.thread.join(5)

            with self.assertRaisesRegex(ValueError, 'paid queue'):
                Jobs(folder, render)
            paused = Jobs(folder, render, ledger=ledger, billing='paused')
            try:
                from webos_compute.jobs import ComputeUnavailable
                self.assertEqual(paused.quote(user, 'image'), {'available': '0', 'price': '1', 'canSubmit': False})
                with self.assertRaisesRegex(ComputeUnavailable, 'paused'):
                    paused.submit(user, 'new', request_id=str(uuid.uuid4()))
                with paused.db(write=True) as db:
                    paused._finish(db, uncertain, 'failed', None, None)
                paused.wake.set()
                self.assertEqual(self.wait_for(paused, user, uncertain, 'failed')['payment'], 'released')
                self.assertEqual(ledger.statement(user)['available'], '1')
                entries = ledger.statement(user)['entries']
                self.assertEqual([entry['reference'] for entry in entries if entry['kind'] == 'hold' and
                                  entry['status'] == 'posted'], ['gpu:' + first])
            finally:
                paused.close()
                paused.thread.join(5)

    def test_payment_recovers_when_a_ledger_write_outlives_the_coordinator_write(self):
        from webos_ledger import Ledger

        with TemporaryDirectory() as folder:
            treasury = 'user:' + str(uuid.uuid4())
            user = 'user:' + str(uuid.uuid4())
            request = str(uuid.uuid4())
            ledger = Ledger(Path(folder) / 'ledger', create=True)
            ledger.initialize(treasury)
            ledger.grant(treasury, 'test', user, 1)

            self.check_interrupted_payment(folder, user, request, ledger, lambda: ledger.statement(user))

    @unittest.skipUnless(os.getenv('WEBOS_TEST_COMPUTE_SERVICE'), 'requires a synthetic paid queue')
    def test_postgres_payment_recovers_after_worker_restart(self):
        from cryptography.hazmat.primitives.asymmetric import ec
        from webos_accounts import Config, jose
        from webos_accounts.postgres import PostgresAccountsService
        from webos_ledger.postgres import PostgresLedgerGateway
        from types import SimpleNamespace

        origin = os.environ['WEBOS_TEST_ORIGIN']
        self.assertTrue(origin.startswith('http://127.0.0.1:'))
        issuer = PostgresAccountsService(
            Config(Path(os.environ['WEBOS_TEST_ISSUER_DIR']), Path(os.environ['WEBOS_TEST_PUBLIC_DIR']), origin=origin),
            pg_service=os.environ['WEBOS_TEST_DIRECTORY_SERVICE'],
        )
        gateway = PostgresLedgerGateway(
            os.environ['WEBOS_TEST_LEDGER_SERVICE'], origin, jose.thumbprint(issuer.jwk),
            compute_service=os.environ['WEBOS_TEST_COMPUTE_SERVICE'],
        )
        with open(os.environ['WEBOS_TEST_LEDGER_OWNER']) as credentials:
            operator = json.load(credentials)
        key = jose.public_jwk(ec.generate_private_key(ec.SECP256R1()))
        identity = issuer.enter(dict(operation='signin', username=operator['username'], password=operator['password']),
                                key, '/api/v1/auth')['identity']
        principal = SimpleNamespace(**identity)
        def statement():
            return gateway.dispatch(principal, {'resource': 'ledger', 'operation': 'statement'})
        with TemporaryDirectory() as folder:
            self.check_interrupted_payment(folder, principal.sub, str(uuid.uuid4()), gateway.ledger, statement)

    def check_interrupted_payment(self, folder, user, request, ledger, statement):
        starting_held = int(statement()['held'])
        starting_balance = int(statement()['balance'])
        class Interrupted:
            def reserve(self, *args):
                ledger.reserve(*args)
                raise sqlite3.OperationalError('test after reserve commit')

        jobs = Jobs(folder, lambda _: self.fail('Unconfirmed admission ran'), ledger=Interrupted(), billing='enabled')
        try:
            with self.assertRaises(sqlite3.OperationalError):
                jobs.submit(user, 'request', request_id=request)
            self.assertEqual(jobs.status(user, request)['state'], 'reserving')
            self.assertEqual(int(statement()['held']), starting_held + 1)
        finally:
            jobs.close()
            jobs.thread.join(5)

        class InterruptedSettlement:
            reserve = staticmethod(ledger.reserve)

            def settle(self, *args):
                ledger.settle(*args)
                raise sqlite3.OperationalError('test after settlement commit')

        calls = []
        def render(data):
            calls.append(data)
            return {'text': 'answer'}

        jobs = Jobs(folder, render, ledger=InterruptedSettlement(), billing='paused')
        try:
            self.wait_for(jobs, user, request, 'settling')
            deadline = time.monotonic() + 5
            while int(statement()['held']) != starting_held:
                self.assertLess(time.monotonic(), deadline)
                time.sleep(.01)
        finally:
            jobs.close()
            jobs.thread.join(5)
        jobs = Jobs(folder, lambda _: self.fail('Recovered work ran again'), ledger=ledger, billing='paused')
        try:
            self.assertEqual(self.wait_for(jobs, user, request, 'done')['payment'], 'charged')
            self.assertEqual(calls, ['request'])
            self.assertEqual(sum(entry['reference'] == 'gpu:' + request and entry['delta'] == '-1' for entry in statement()['entries']), 1)
        finally:
            jobs.close()
            jobs.thread.join(5)
        self.assertEqual(int(statement()['balance']), starting_balance - 1)

    def test_request_replay_survives_result_expiry_and_restart(self):
        with TemporaryDirectory() as folder:
            request = str(uuid.uuid4())
            calls = []

            def render(payload):
                calls.append(payload)
                return {'result': 42}

            jobs = Jobs(folder, render, worker='test-worker')
            try:
                data = {'prompt': 'private test input', 'seed': 10}
                self.assertEqual(jobs.submit('alice', data, request_id=request)['job'], request)
                self.assertEqual(jobs.submit('alice', dict(reversed(list(data.items()))),
                                             request_id=request)['job'], request)
                with self.assertRaises(Denied):
                    jobs.submit('bob', data, request_id=request)
                with self.assertRaises(Denied):
                    jobs.submit('alice', {'prompt': 'different'}, request_id=request)
                deadline = time.monotonic() + 5
                while jobs.status('alice', request)['state'] != 'done':
                    self.assertLess(time.monotonic(), deadline)
                    time.sleep(.01)
                with jobs.db() as db:
                    audit = db.execute("""SELECT owner,kind,worker,outcome,
                                              started_at-submitted_at,worker_seconds,fingerprint
                                          FROM compute_requests WHERE id=?""", (request,)).fetchone()
                    db.execute("DELETE FROM jobs WHERE id=?", (request,))
                self.assertEqual(audit[:4], ('alice', 'image', 'test-worker', 'done'))
                self.assertGreaterEqual(audit[4], 0)
                self.assertGreaterEqual(audit[5], 0)
                self.assertEqual(len(audit[6]), 64)
            finally:
                jobs.close()
                jobs.thread.join(5)
            jobs = Jobs(folder, render, worker='test-worker')
            try:
                self.assertEqual(jobs.status('alice', request), {'job':request,'state':'done','resultExpired':True})
                self.assertEqual(jobs.submit('alice', data, request_id=request)['state'], 'done')
                self.assertEqual(calls, [data])
            finally:
                jobs.close()
                jobs.thread.join(5)

    def test_concurrent_tabs_and_queued_accounts(self):
        finish=threading.Event()
        started=threading.Event()
        def render(data):
            started.set()
            self.assertTrue(finish.wait(5))
            return {'value':data}
        with TemporaryDirectory() as folder:
            jobs=Jobs(folder,render)
            try:
                def submit(_):
                    try:return jobs.submit('alice',1)['job']
                    except AllowanceExceeded:return None
                with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
                    accepted=list(filter(None,pool.map(submit,range(12))))
                self.assertEqual(len(accepted),1)
                self.assertTrue(started.wait(2))
                other=jobs.submit('bob',2)['job']
                with self.assertRaises(AllowanceExceeded):jobs.submit('bob',3)
                with self.assertRaises(Denied):jobs.status('alice',other)
                self.assertEqual(jobs.counts(),{'waiting':1,'running':1,'uncertain':0})
                finish.set()
                for _ in range(100):
                    if jobs.status('bob',other)['state']=='done':break
                    time.sleep(.02)
                self.assertEqual(jobs.status('bob',other)['value'],2)
                self.assertEqual(jobs.submit('alice',4)['state'],'queued')
            finally:
                finish.set(); jobs.close(); jobs.thread.join(5)
