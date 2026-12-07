"""Run the paid compute coordinator against its scoped PostgreSQL service."""

from contextlib import closing, contextmanager
from uuid import uuid4
import sqlite3

import psycopg

from webos_storage.policy import Denied
from webos_storage.transfers import AllowanceExceeded

from .jobs import ComputeUnavailable, Jobs, PRICES, QueueUnavailable


class PostgresJobs(Jobs):
    def __init__(self, directory, render=None, *, service, ledger, billing, **options):
        if billing not in ('enabled', 'paused') or not getattr(ledger, 'database', None):
            raise ValueError('The PostgreSQL queue requires the bound PostgreSQL compute ledger')
        self.service = service
        self.coordinator = uuid4()
        super().__init__(directory, render, ledger=ledger, billing=billing, **options)

    def _initialize(self):
        # Guard the empty-queue cutover. A nonempty SQLite source requires a
        # frozen migration before any PostgreSQL worker can start.
        if self.path.exists() or self.path.is_symlink():
            if self.path.is_symlink() or not self.path.is_file():
                raise ValueError('The retained SQLite queue must be a regular file')
            with closing(sqlite3.connect(self.path.resolve().as_uri()+'?mode=ro', uri=True)) as old:
                if any(old.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone()
                       for table in ('jobs', 'compute_requests', 'compute_payments')):
                    raise ValueError('Freeze and migrate the nonempty SQLite compute queue before cutover')
        with self.db(write=True) as db:
            binding = db.execute("""
                SELECT current_database(),inet_server_addr(),inet_server_port(),rolsuper,rolbypassrls,
                    has_table_privilege('webos_compute.request','SELECT'),
                    has_function_privilege('webos_compute.start_queue(uuid)','EXECUTE'),
                    EXISTS(SELECT FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
                           WHERE n.nspname='webos_ledger' AND p.proname='compute_charge'
                           AND has_function_privilege(p.oid,'EXECUTE'))
                FROM pg_roles WHERE rolname=current_user
            """).fetchone()
            if not binding or binding[:3] != self.ledger.database or binding[3:] != (False, False, False, True, False):
                raise ValueError('Configure a scoped compute queue login on the Ledger database')
            db.execute('SELECT webos_compute.start_queue(%s)', (self.coordinator,))

    def _connect(self):
        return psycopg.connect(service=self.service, connect_timeout=4,
            options='-c search_path=pg_catalog -c lock_timeout=4000 -c statement_timeout=15000')

    @contextmanager
    def db(self, *, write=False):
        try:
            with self._connect() as db:
                yield db
        except psycopg.Error as error:
            if isinstance(error, psycopg.OperationalError) or error.sqlstate in ('55P03', '57014', '40P01', '40001', 'WQ001'):
                raise QueueUnavailable('Compute queue unavailable. Retry with the same request ID.') from None
            raise

    def _admit(self, owner, job, kind, data, fingerprint):
        route = self.routes.get(kind)
        with self.db(write=True) as db:
            (outcome,) = db.execute('SELECT webos_compute.admit(%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                (self.coordinator, job, owner, kind, fingerprint, route[1] if route else None,
                 data, PRICES.get(kind), self.paused(kind))).fetchone()
        if outcome == 'owner_conflict':
            raise Denied('Job unavailable')
        if outcome == 'request_conflict':
            raise Denied('Start a new compute request before changing its inputs')
        if outcome == 'paused':
            raise ComputeUnavailable('New GPU requests are paused.')
        if outcome == 'unavailable':
            raise ComputeUnavailable('This GPU worker is unavailable.')
        if outcome == 'owner_busy':
            raise AllowanceExceeded('Finish your current compute request before submitting another')
        if outcome == 'queue_full':
            raise AllowanceExceeded('Compute queue full')
        if outcome not in ('existing', 'queued'):
            raise ValueError('Unexpected compute admission result')
        return outcome == 'queued'

    def _payment(self, db, job):
        return db.execute('SELECT * FROM webos_compute.payment_for(%s,%s)', (self.coordinator, job)).fetchone()

    def _record_payment(self, db, job, state):
        db.execute('SELECT webos_compute.record_payment(%s,%s,%s)', (self.coordinator, job, state))

    def _pending_payments(self):
        with self.db() as db:
            return db.execute('SELECT * FROM webos_compute.pending_payments()').fetchall()

    @staticmethod
    def _request_status(db, owner, job):
        return db.execute('SELECT * FROM webos_compute.status(%s,%s)', (owner, job)).fetchone()

    @staticmethod
    def _legacy_status(db, owner, job):
        return None

    def counts(self):
        with self.db() as db:
            counts = dict(db.execute('SELECT * FROM webos_compute.counts()').fetchall())
        return {'waiting': counts.get('queued', 0), 'running': counts.get('running', 0),
                'uncertain': counts.get('uncertain', 0)}

    def _claim(self, slot=0):
        with self.db(write=True) as db:
            return db.execute('SELECT * FROM webos_compute.claim_slot(%s,%s,%s)',
                              (self.coordinator, list(self.routes), slot)).fetchone()

    def _finish(self, db, job, state, output, elapsed):
        db.execute('SELECT webos_compute.finish(%s,%s,%s,%s,%s)', (self.coordinator, job, state, output, elapsed))
