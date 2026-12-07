"""Persist compute requests, worker outcomes and their CodiCoin reconciliation."""

from contextlib import closing, contextmanager
from hashlib import sha256
import json
import logging
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import time

from webos_storage.policy import Denied
from webos_storage.transfers import AllowanceExceeded

LOG = logging.getLogger(__name__)
REQUEST_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
PRICES = {"image": 1, "llm": 1, "ai-chat": 1}
DESCRIPTIONS = {"image": "GPU image request", "llm": "GPU LLM request", "ai-chat": "GPU LLM request"}


class ComputeUnavailable(ValueError):
    pass


class QueueUnavailable(OSError):
    pass


class Jobs:
    def __init__(self, directory, render=None, *, text_render=None, worker="llm-49/nvidia:0",
                 text_worker=None, ledger=None, billing="legacy", chat_render=None):
        if billing not in ("legacy", "enabled", "paused"):
            raise ValueError("Invalid GPU billing mode")
        if billing != "legacy" and ledger is None:
            raise ValueError("GPU billing requires Ledger")
        self.path = Path(directory) / "compute-jobs.sqlite3"
        self.routes = {}
        if render is not None:
            self.routes["image"] = (render, worker)
        if text_render is not None:
            self.routes["llm"] = (text_render, text_worker or worker)
        if chat_render is not None:
            if ledger is None or billing == "legacy":
                raise ValueError("AI Chat requires paid compute.")
            from .ai_chat import WORKER
            self.routes["ai-chat"] = (chat_render, WORKER)
        self.ledger = ledger
        self.billing = billing
        self.wake = threading.Event()
        self.chat_wake = threading.Event()
        self.stop = threading.Event()
        self._initialize()
        self.thread = threading.Thread(target=self.run, daemon=True, name="webos-compute-worker")
        self.thread.start()

    def _initialize(self):
        with self.db(write=True) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS jobs(
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, state TEXT NOT NULL,
                input TEXT, output TEXT, finished REAL)""")
            db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS active_owner ON jobs(owner)
                       WHERE state IN ('queued','running','uncertain')""")
            db.execute("""CREATE TABLE IF NOT EXISTS compute_requests (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, kind TEXT NOT NULL,
                fingerprint TEXT NOT NULL, worker TEXT NOT NULL,
                submitted_at REAL NOT NULL, started_at REAL, finished_at REAL,
                worker_seconds REAL,
                outcome TEXT NOT NULL CHECK(outcome IN ('queued','running','uncertain','done','failed'))
            ) STRICT""")
            db.execute("""CREATE TABLE IF NOT EXISTS compute_payments (
                id TEXT PRIMARY KEY REFERENCES compute_requests(id),
                price INTEGER NOT NULL CHECK(price > 0),
                state TEXT NOT NULL CHECK(state IN ('reserving','held','charged','released','declined'))
            ) STRICT""")
            db.execute("CREATE INDEX IF NOT EXISTS compute_payment_state ON compute_payments(state, id)")
            if self.billing == "legacy" and db.execute("SELECT 1 FROM compute_payments LIMIT 1").fetchone():
                raise ValueError("Use paused or enabled billing for an existing paid queue")
            db.execute("UPDATE compute_requests SET outcome='uncertain' WHERE outcome='running'")
            db.execute("UPDATE jobs SET state='uncertain' WHERE state='running'")

    @contextmanager
    def db(self, *, write=False):
        with closing(sqlite3.connect(self.path, timeout=8)) as conn:
            conn.execute("PRAGMA foreign_keys=ON")
            with conn:
                if write:
                    conn.execute("BEGIN IMMEDIATE")
                yield conn

    def quote(self, owner, kind):
        if kind not in self.routes:
            raise ComputeUnavailable("This GPU worker is unavailable.")
        if self.billing == "legacy":
            return {"price": "0", "canSubmit": True}
        balance = self.ledger.statement(owner, limit=1)["available"]
        return {"price": str(PRICES[kind]), "available": balance, "canSubmit": not self.paused(kind)}

    def paused(self, kind):
        return self.billing == "paused" and not (kind == "ai-chat" and kind in self.routes)

    @staticmethod
    def _prune(db):
        db.execute("""DELETE FROM jobs WHERE finished < ?
                   AND NOT EXISTS (SELECT 1 FROM compute_payments p WHERE p.id=jobs.id AND p.state IN ('held','reserving'))""",
                   (time.time()-600,))
        db.execute("""DELETE FROM jobs WHERE id IN (
                   SELECT j.id FROM jobs j LEFT JOIN compute_payments p USING(id)
                   WHERE j.finished IS NOT NULL AND (p.state IS NULL OR p.state NOT IN ('reserving','held'))
                   ORDER BY j.finished DESC LIMIT -1 OFFSET 32)""")

    def submit(self, owner, payload, *, request_id=None, kind="image"):
        if ((request_id is not None and (not isinstance(request_id, str) or not REQUEST_ID.fullmatch(request_id)))
                or (request_id is None and self.billing != "legacy")):
            raise Denied("A valid compute request ID is required")
        job = request_id or secrets.token_urlsafe(18)
        data = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        fingerprint = sha256(data.encode()).hexdigest()
        accepted = self._admit(owner, job, kind, data, fingerprint)
        # A crash after this commit is recoverable. The worker cannot run the
        # request until the exact same hold has been confirmed in the ledger.
        try:
            if accepted and self.billing == "legacy":
                return {"job": job, "state": "queued"}
            self._advance_payment(job)
            return self._status(owner, job, include_result=False)
        finally:
            self.wake.set()
            self.chat_wake.set()

    def _admit(self, owner, job, kind, data, fingerprint):
        with self.db(write=True) as db:
            prior = db.execute("SELECT owner,kind,fingerprint FROM compute_requests WHERE id=?", (job,)).fetchone()
            if prior is not None:
                if prior[0] != owner:
                    raise Denied("Job unavailable")
                if prior[1:] != (kind, fingerprint):
                    raise Denied("Start a new compute request before changing its inputs")
            else:
                if self.paused(kind):
                    raise ComputeUnavailable("New GPU requests are paused.")
                if kind not in self.routes:
                    raise ComputeUnavailable("This GPU worker is unavailable.")
                self._prune(db)
                if db.execute("""SELECT 1 FROM jobs WHERE owner=? AND state IN ('queued','running','uncertain')
                             UNION ALL SELECT 1 FROM compute_requests r JOIN compute_payments p USING(id)
                             WHERE r.owner=? AND p.state IN ('reserving','held') LIMIT 1""", (owner, owner)).fetchone():
                    raise AllowanceExceeded("Finish your current compute request before submitting another")
                if db.execute("SELECT count(*) FROM jobs WHERE state='queued'").fetchone()[0] >= 16:
                    raise AllowanceExceeded("Compute queue full")
                db.execute("INSERT INTO jobs VALUES(?,?,'queued',?,NULL,NULL)", (job, owner, data))
                db.execute("""INSERT INTO compute_requests(id,owner,kind,fingerprint,worker,submitted_at,outcome)
                           VALUES(?,?,?,?,?,?,'queued')""", (job, owner, kind, fingerprint, self.routes[kind][1], time.time()))
                if self.billing != "legacy":
                    db.execute("INSERT INTO compute_payments VALUES(?,?,'reserving')", (job, PRICES[kind]))
        return prior is None

    def _advance_payment(self, job):
        if self.ledger is None:
            return
        from webos_ledger import InsufficientCredits, RetiredAccount

        with self.db(write=True) as db:
            payment = self._payment(db, job)
            if payment is None:
                return
            owner, kind, outcome, price, state = payment
            reference = "gpu:" + job
            if state == "reserving":
                try:
                    hold = self.ledger.reserve(reference, owner, price, DESCRIPTIONS[kind])
                except (InsufficientCredits, RetiredAccount):
                    self._finish(db, job, "failed", None, None)
                    state = "declined"
                else:
                    if hold["status"] != "held":
                        raise ValueError("Expected an active GPU hold")
                    state = "held"
            elif state == "held" and outcome == "done":
                self.ledger.settle(reference, owner)
                state = "charged"
            elif state == "held" and outcome == "failed":
                self.ledger.release(reference, owner)
                state = "released"
            else:
                return
            self._record_payment(db, job, state)

    def _reconcile_payments(self):
        if self.ledger is None:
            return
        from webos_ledger import LedgerError

        pending = self._pending_payments()
        for job, in pending:
            try:
                self._advance_payment(job)
            except (LedgerError, OSError, sqlite3.Error) as exc:
                LOG.warning("Compute payment reconciliation will retry (%s)", type(exc).__name__)

    @staticmethod
    def _payment(db, job):
        return db.execute("""SELECT r.owner,r.kind,r.outcome,p.price,p.state FROM compute_payments p
                                  JOIN compute_requests r USING(id) WHERE id=?""", (job,)).fetchone()

    @staticmethod
    def _record_payment(db, job, state):
        db.execute("UPDATE compute_payments SET state=? WHERE id=?", (state, job))

    def _pending_payments(self):
        with self.db() as db:
            return db.execute("""SELECT p.id FROM compute_payments p JOIN compute_requests r USING(id)
                                  WHERE p.state='reserving' OR (p.state='held' AND r.outcome IN ('done','failed'))""").fetchall()

    def status(self, owner, job):
        return self._status(owner, job, include_result=True)

    def _status(self, owner, job, *, include_result):
        with self.db() as db:
            row = self._request_status(db, owner, job)
            legacy = self._legacy_status(db, owner, job) if row is None else None
        if row is not None:
            state, payment, output = row
            if payment is not None and state in ("done", "failed") and payment == "held":
                state = "settling"
            if payment == "reserving":
                state = "reserving"
            status = {"job": job, "state": state}
            if payment is not None:
                status["payment"] = payment
            if include_result and state == "done":
                status.update(json.loads(output) if output else {"resultExpired": True})
            return status
        if legacy is None:
            raise Denied("Job unavailable")
        state, output = legacy
        return {"job": job, "state": state, **(json.loads(output) if include_result and output else {})}

    @staticmethod
    def _request_status(db, owner, job):
        return db.execute("""SELECT r.outcome,p.state,j.output FROM compute_requests r
                               LEFT JOIN compute_payments p USING(id) LEFT JOIN jobs j USING(id)
                               WHERE r.owner=? AND r.id=?""", (owner, job)).fetchone()

    @staticmethod
    def _legacy_status(db, owner, job):
        return db.execute("SELECT state,output FROM jobs WHERE owner=? AND id=?", (owner, job)).fetchone()

    def counts(self):
        with self.db() as db:
            counts = dict(db.execute("SELECT state,count(*) FROM jobs GROUP BY state"))
        return {"waiting": counts.get("queued", 0), "running": counts.get("running", 0),
                "uncertain": counts.get("uncertain", 0)}

    def _claim(self, slot=0):
        kinds = ('ai-chat',) if slot == 1 else tuple(self.routes)
        if not kinds:
            return None
        with self.db(write=True) as db:
            self._prune(db)
            routed = ",".join("?" for _ in kinds)
            row = db.execute(f"""SELECT j.id,j.input,coalesce(r.kind,'image')
                                FROM jobs j LEFT JOIN compute_requests r USING(id)
                                LEFT JOIN compute_payments p USING(id) WHERE j.state='queued'
                                  AND (p.state IS NULL OR p.state='held')
                                  AND coalesce(r.kind,'image') IN ({routed})
                                  AND NOT EXISTS (SELECT 1 FROM jobs WHERE state='uncertain')
                                ORDER BY j.rowid LIMIT 1""", kinds).fetchone()
            if row:
                db.execute("UPDATE jobs SET state='running' WHERE id=?", (row[0],))
                db.execute("UPDATE compute_requests SET outcome='running',started_at=? WHERE id=?", (time.time(), row[0]))
            return row

    @staticmethod
    def _finish(db, job, state, output, elapsed):
        finished = None if state == "uncertain" else time.time()
        db.execute("UPDATE jobs SET state=?,input=NULL,output=?,finished=? WHERE id=?",
                   (state, output, finished, job))
        db.execute("UPDATE compute_requests SET outcome=?,worker_seconds=?,finished_at=? WHERE id=?",
                   (state, elapsed, finished, job))

    def run(self):
        if 'ai-chat' not in self.routes:
            self._run_slot(0, self.wake)
            return
        chat = threading.Thread(target=self._run_slot, args=(1, self.chat_wake),
                                name="webos-chat-worker", daemon=True)
        chat.start()
        try:
            self._run_slot(0, self.wake)
        finally:
            self.stop.set()
            self.chat_wake.set()
            chat.join()

    def _run_slot(self, slot, wake):
        while not self.stop.is_set():
            wake.clear()
            try:
                self._reconcile_payments()
                row = self._claim(slot)
            except (OSError, sqlite3.Error) as exc:
                LOG.warning("Compute queue will retry (%s)", type(exc).__name__)
                wake.wait(5)
                continue
            if not row:
                wake.wait(5)
                continue
            job, payload, kind = row
            started = time.monotonic()
            output = None
            try:
                output = json.dumps(self.routes[kind][0](json.loads(payload)))
                state = "done"
            except ConnectionError:
                state = "uncertain"
            except Exception:
                state = "failed"
            elapsed = None if state == "uncertain" else time.monotonic()-started
            while True:
                try:
                    with self.db(write=True) as db:
                        self._finish(db, job, state, output, elapsed)
                    break
                except (OSError, sqlite3.Error) as exc:
                    LOG.warning("Worker outcome write will retry (%s)", type(exc).__name__)
                    if self.stop.wait(2):
                        # The next coordinator will treat the running job as uncertain.
                        return

    def close(self):
        self.stop.set()
        self.wake.set()
        self.chat_wake.set()
