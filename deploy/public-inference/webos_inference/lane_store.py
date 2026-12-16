"""Opt-in bridge between a metadata ticket and native, signed meter orders."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import hmac
from uuid import UUID

from .lane_queue import Scope, Queue, QueueError
from .store import InferenceError


@dataclass(frozen=True, repr=False)
class Reservation:
    id: UUID
    scope: Scope
    turn: bytes
    body: bytes
    timeout_s: int


def _binding(key, retry_key, fingerprint):
    # Include the random key ID, not the API credential. All fields except
    # the last have fixed widths. Browser identity is separately checked.
    owner = hashlib.sha256(key["owner"].encode()).digest()
    return hashlib.sha256(key["id"].bytes + owner + fingerprint + (retry_key or "").encode()).digest()


def _missing():
    return InferenceError(404, "not_found", "No matching turn.")


def _changed():
    return InferenceError(409, "job_changed", "Check the existing turn status.")


@contextmanager
def _errors():
    try:
        yield
    except QueueError as exc:
        messages = {404:"No matching turn.", 409:"This turn already has a different request.",
                    429:"All eligible lanes are busy. Retry shortly.", 503:"Admission is unavailable."}
        raise InferenceError(exc.status, exc.code, messages[exc.status]) from None


class LaneStore:
    def __init__(self, epoch, *, clock=None):
        self.epoch = epoch
        self.queue = Queue(clock)

    def enqueue(self, store, key, retry_key, fingerprint, scope, turn, body, slots, *,
                public=False, affinity=None):
        with _errors(), store.transaction() as db:
            previous = store._replay(db, key, retry_key, fingerprint, scope)
            if previous:
                return previous
            t = self.queue.enqueue(db, scope, turn, body, slots, epoch=self.epoch,
                                   public=public, affinity=affinity)
            binding = _binding(key, retry_key, fingerprint)
            if t.duplicate:
                if not db.execute("SELECT 1 FROM lane_ticket WHERE id=%s AND native_binding=%s",
                                  (t.id, binding)).fetchone():
                    raise _changed()
            else:
                db.execute("UPDATE lane_ticket SET native_binding=%s WHERE id=%s", (binding, t.id))
            return t

    def status(self, db, scope, ticket):
        with _errors():
            return self.queue.status(db, scope, ticket)

    def by_turn(self, db, scope, turn):
        with _errors():
            return self.queue.by_turn(db, scope, turn)

    def cancel(self, db, scope, ticket):
        from .metering import Metering
        with _errors():
            row = db.execute("""SELECT request_id,state FROM lane_ticket
                WHERE id=%s AND owner_key=%s AND session_key=%s FOR UPDATE""",
                (ticket, scope.owner, scope.session)).fetchone()
            if not row:
                raise _missing()
            if row["state"] in ("dispatched", "running"):
                # The grant, cancellation and saving the reply all lock this
                # ticket first. A saved reply or prior terminal outcome wins.
                job = row["request_id"]
                request, order = Metering.lock(db, job)
                if request["status"] == "running" and not order["terminal"] and not order["settled_at"]:
                    Metering.finish(db, job, "cancelled")
                    self.settle(db, job)
            return self.queue.cancel(db, scope, ticket)

    def validate(self, db, lane, key, retry_key, fingerprint):
        with _errors():
            if not db.execute("""SELECT 1 FROM lane_ticket WHERE id=%s AND owner_key=%s
                AND session_key=%s AND turn_key=%s AND body_key=%s AND native_binding=%s
                AND epoch=%s FOR UPDATE""", (lane.id, lane.scope.owner, lane.scope.session,
                lane.turn, lane.body, _binding(key, retry_key, fingerprint), self.epoch)).fetchone():
                raise _missing()

    def claim(self, db, lane):
        if not self.queue.claim(db, lane.id, self.epoch):
            raise _changed()

    def start(self, db, lane, job):
        if not self.queue.start(db, lane.id, self.epoch, job, timeout_s=lane.timeout_s):
            raise _changed()

    @staticmethod
    def lock(db, job):
        return db.execute("""SELECT id,lane,state,native_binding,cancel_requested_at FROM lane_ticket
                             WHERE request_id=%s FOR UPDATE""", (job,)).fetchone()

    @staticmethod
    def verify(db, ticket, job, group, slot):
        # Ticket, request and order are already locked. Verify the original
        # authenticated principal and request again before creating a hold.
        row = db.execute("""SELECT k.id,k.owner,r.retry_key,r.fingerprint FROM request r
            JOIN api_key k ON k.id=r.key_id AND k.owner=r.owner
            JOIN webos_identity.account a ON a.subject=k.owner
            WHERE r.id=%s AND r.model=%s AND k.revoked_at IS NULL AND NOT a.disabled
            FOR SHARE OF k""", (job, group)).fetchone()
        if (ticket["lane"] != slot or not row or not row["fingerprint"] or not ticket["native_binding"]
                or not hmac.compare_digest(ticket["native_binding"],
                                           _binding(row, row["retry_key"], row["fingerprint"]))):
            raise _changed()

    def grant(self, db, ticket, job, replay):
        if replay:
            # Do not acknowledge an old grant once its execution is uncertain.
            self.queue._lock(db)
            if not db.execute("""SELECT 1 FROM lane_ticket
                                WHERE id=%s AND state='running'""", (ticket["id"],)).fetchone():
                raise _changed()
        elif not self.queue.authorize(db, job):
            raise _changed()

    def settle(self, db, job):
        # Caller holds ticket, request and meter_order locks in that order.
        # Only native settlement can release a granted execution. A lost reply
        # or disputed receipt must keep the physical slot quarantined.
        db.execute("""UPDATE lane_ticket t SET
            cancel_requested_at=CASE WHEN o.terminal='cancelled' AND t.authorized IS NOT NULL
                THEN coalesce(t.cancel_requested_at,clock_timestamp()) ELSE t.cancel_requested_at END,
            state=CASE
            WHEN o.settled_at IS NULL AND o.terminal='cancelled' AND t.state='running' THEN 'running'
            WHEN o.settled_at IS NULL THEN 'unknown'
            WHEN r.status='completed' THEN 'done'
            WHEN r.status='cancelled' THEN 'cancelled'
            WHEN t.is_public AND r.status='tier_busy' AND o.execution IS NULL THEN 'tier_busy'
            WHEN t.deadline<=coalesce(%s::timestamptz,clock_timestamp()) AND o.execution IS NULL THEN 'expired'
            ELSE 'failed' END
            FROM request r JOIN meter_order o ON r.id=o.request_id
            WHERE r.id=%s AND t.request_id=r.id AND t.state IN ('dispatched','running','unknown')
              AND (o.terminal IS NOT NULL OR o.settled_at IS NOT NULL)""",
            (self.queue.clock() if self.queue.clock else None, job))

    def recover(self, db):
        from .metering import Metering
        self.queue._lock(db)
        rows = db.execute("""SELECT t.request_id FROM lane_ticket t
              JOIN meter_order o ON o.request_id=t.request_id
              WHERE t.state='unknown' AND o.terminal IS NULL AND o.settled_at IS NULL
              ORDER BY t.seq LIMIT 100 FOR UPDATE OF t SKIP LOCKED""").fetchall()
        for row in rows:
            Metering.finish(db, row["request_id"], "interrupted")
            self.settle(db, row["request_id"])
        return len(rows)
