"""Metadata-only lane admission. The caller owns the READ COMMITTED transaction."""
from dataclasses import dataclass
from datetime import datetime, timedelta
import hashlib
import hmac
import re
from uuid import UUID, uuid4

ACTIVE = "('waiting','claimed','dispatched','running','unknown')"
LEASE = timedelta(seconds=30)
WAIT = timedelta(seconds=600)


class QueueError(Exception):
    pass


class Busy(QueueError):
    status, code, retry_after = 429, "tier_busy", 2


class Missing(QueueError):
    status, code = 404, "not_found"


class Conflict(QueueError):
    status, code = 409, "idempotency_conflict"


class Fenced(QueueError):
    status, code = 503, "service_unavailable"


def _digest(value):
    if not isinstance(value, bytes) or len(value) != 32:
        raise ValueError("expected a 32-byte keyed digest")
    return value


@dataclass(frozen=True, repr=False)
class Scope:
    owner: bytes
    session: bytes

    def __post_init__(self):
        _digest(self.owner)
        _digest(self.session)


@dataclass(frozen=True)
class Ticket:
    id: UUID
    lane: str
    state: str
    position: int | None
    admitted: datetime
    deadline: datetime
    duplicate: bool = False


def choose(loads, public=False):
    """Pairs of depth and last serial for verified, healthy, eligible lanes."""
    candidates = [(depth, serial, lane) for lane, (depth, serial) in loads.items()
                  if 0 <= depth < (1 if public else 3)]
    if not candidates:
        raise Busy()
    return min(candidates)[2]


class Queue:
    def __init__(self, clock=None):
        self.clock = clock  # Tests only. Live processes must share the DB clock.

    @staticmethod
    def _admission_locks(db, owner, turn, eligible, public):
        def key(data):
            return int.from_bytes(hashlib.sha256(data).digest()[:4], "big", signed=True)

        # Hash collisions only serialize otherwise unrelated insertions.
        keys = [(116290, key(owner + _digest(turn)))]
        keys.extend((116291, i) for i in sorted({key(lane.encode()) for lane in eligible}))
        for args in keys:
            if public:
                if not db.execute("SELECT pg_try_advisory_xact_lock(%s,%s) AS ok", args).fetchone()["ok"]:
                    raise Busy()
            else:
                db.execute("SELECT pg_advisory_xact_lock(%s,%s)", args)

    def _lock(self, db):
        if db.autocommit and not db.info.transaction_status:
            raise ValueError("an explicit transaction is required")
        if db.execute("SHOW transaction_isolation").fetchone()["transaction_isolation"] != "read committed":
            raise ValueError("READ COMMITTED required")
        now = self.clock() if self.clock else db.execute("SELECT clock_timestamp() AS t").fetchone()["t"]
        # Only insertions serialize. State changes never increase occupancy.
        # Stale rows currently owned by another transaction stay closed.
        db.execute("""UPDATE webos_inference.lane_epoch SET fenced=true WHERE epoch IN
                      (SELECT epoch FROM webos_inference.lane_epoch
                       WHERE NOT fenced AND lease_until <= %s FOR UPDATE SKIP LOCKED)""", (now,))
        db.execute(f"""
            UPDATE webos_inference.lane_ticket
            SET state = CASE WHEN state IN ('dispatched','running') THEN 'unknown'
                             WHEN deadline <= %(now)s THEN 'expired' ELSE 'abandoned' END
            WHERE id IN (
                SELECT t.id FROM webos_inference.lane_ticket t
                JOIN webos_inference.lane_epoch e ON e.epoch=t.epoch
                WHERE t.state IN {ACTIVE} AND t.state <> 'unknown'
                  AND (e.fenced OR e.lease_until <= %(now)s OR
                       CASE WHEN state='running'
                       THEN authorized + timeout_s * interval '1 second' <= %(now)s
                       ELSE deadline <= %(now)s END)
                FOR UPDATE OF t SKIP LOCKED
            )
        """, {"now": now})
        return now

    def register(self, db, epoch):
        now = self._lock(db)
        if not db.execute("""INSERT INTO webos_inference.lane_epoch(epoch,lease_until)
                            VALUES (%s,%s) ON CONFLICT DO NOTHING""", (epoch, now+LEASE)).rowcount:
            raise Fenced()

    def heartbeat(self, db, epoch):
        now = self._lock(db)
        if not db.execute("""UPDATE webos_inference.lane_epoch SET lease_until=%s
                             WHERE epoch=%s AND NOT fenced AND lease_until>%s""", (now+LEASE, epoch, now)).rowcount:
            raise Fenced()

    def shutdown(self, db, epoch):
        self._lock(db)
        db.execute("UPDATE webos_inference.lane_epoch SET fenced=true WHERE epoch=%s", (epoch,))
        self._lock(db)

    def recover(self, db):
        self._lock(db)
        return [(r["id"], r["request_id"]) for r in db.execute(
            "SELECT id,request_id FROM webos_inference.lane_ticket WHERE state='unknown' ORDER BY seq"
        )]

    @staticmethod
    def _lookup(db, scope, *, ticket=None, turn=None):
        field, key = ("id", ticket) if ticket is not None else ("turn_key", _digest(turn))
        row = db.execute(f"""SELECT * FROM webos_inference.lane_ticket
                         WHERE owner_key=%s AND {field}=%s ORDER BY seq DESC LIMIT 1""",
                         (scope.owner, key)).fetchone()
        if row and not hmac.compare_digest(row["session_key"], scope.session):
            raise Missing()
        return row

    @staticmethod
    def _ticket(db, row, duplicate=False):
        if not row:
            raise Missing()
        position = None
        if row["state"] in ("waiting", "claimed"):
            position = db.execute(f"""SELECT count(*) AS n FROM webos_inference.lane_ticket
                WHERE lane=%s AND seq < %s AND state IN {ACTIVE}""",
                (row["lane"], row["seq"])).fetchone()["n"]
        state = row["state"]
        if state == "running" and row["cancel_requested_at"] is not None:
            state = "cancelling"
        return Ticket(row["id"], row["lane"], state, position,
                      row["admitted"], row["deadline"], duplicate)

    def status(self, db, scope, id):
        self._lock(db)
        return self._ticket(db, self._lookup(db, scope, ticket=id))

    def by_turn(self, db, scope, turn):
        self._lock(db)
        return self._ticket(db, self._lookup(db, scope, turn=turn))

    def cancel(self, db, scope, id):
        self._lock(db)
        row = self._lookup(db, scope, ticket=id)
        if row and row["state"] in ("waiting", "claimed"):
            row = db.execute("""UPDATE webos_inference.lane_ticket SET state='cancelled'
                                WHERE id=%s AND state IN ('waiting','claimed') RETURNING *""",
                             (id,)).fetchone() or self._lookup(db,scope,ticket=id)
        return self._ticket(db, row)

    def enqueue(self, db, scope, turn, body, lanes, *, epoch, public=False, affinity=None):
        if isinstance(lanes, str):
            raise ValueError("expected a collection of lane names")
        eligible = set(lanes)
        if affinity is not None:
            eligible.intersection_update([affinity])
        if any(not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}", lane) for lane in eligible):
            raise ValueError("invalid lane name")
        self._admission_locks(db, scope.owner, turn, eligible, public)
        now = self._lock(db)
        previous = self._lookup(db, scope, turn=turn)
        if previous:
            if previous["is_public"] != public or not hmac.compare_digest(previous["body_key"], _digest(body)):
                raise Conflict()
            if previous["state"] != "tier_busy" or previous["deadline"] <= now:
                return self._ticket(db, previous, True)
        if not db.execute("""SELECT 1 FROM webos_inference.lane_epoch WHERE epoch=%s
                             AND NOT fenced AND lease_until>%s FOR SHARE""", (epoch, now)).fetchone():
            raise Fenced()
        loads = {}
        for r in db.execute(f"""
            SELECT l.lane, coalesce((SELECT max(seq) FROM webos_inference.lane_ticket
                       WHERE lane=l.lane),0) AS serial, a.depth, a.blocked
            FROM unnest(%s::text[]) AS l(lane)
            CROSS JOIN LATERAL (
                SELECT count(*) AS depth, bool_or(state='unknown') AS blocked
                FROM webos_inference.lane_ticket WHERE lane=l.lane AND state IN {ACTIVE}
            ) a
        """, (sorted(eligible),)):
            if not r["blocked"]:
                loads[r["lane"]] = (r["depth"], r["serial"])
        lane = choose(loads, public)
        admitted = previous["admitted"] if previous else now
        row = db.execute("""INSERT INTO webos_inference.lane_ticket
            (id,epoch,owner_key,session_key,turn_key,body_key,lane,is_public,admitted,deadline,state)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'waiting') RETURNING *""",
            (uuid4(), epoch, scope.owner, scope.session, turn, _digest(body), lane, public,
             admitted, admitted+WAIT)).fetchone()
        return self._ticket(db, row)

    def claim(self, db, id, epoch):
        self._lock(db)
        return bool(db.execute(f"""UPDATE webos_inference.lane_ticket t SET state='claimed'
            WHERE id=%s AND epoch=%s AND state='waiting' AND NOT EXISTS (
                SELECT FROM webos_inference.lane_ticket p WHERE p.lane=t.lane
                AND p.seq<t.seq AND p.state IN {ACTIVE})""", (id, epoch)).rowcount)

    def _transition(self, db, change, condition, params):
        # Sample the grant time in the transition statement, after sweep/lock waits.
        params["test_time"] = self.clock() if self.clock else None
        return bool(db.execute(f"""
            WITH alive AS MATERIALIZED (
                SELECT e.epoch,e.lease_until FROM webos_inference.lane_epoch e
                JOIN webos_inference.lane_ticket t ON t.epoch=e.epoch
                WHERE NOT e.fenced AND {condition} FOR SHARE OF e
            ), gate AS MATERIALIZED (
                SELECT coalesce(%(test_time)s::timestamptz,clock_timestamp()) AS instant, alive.* FROM alive
            )
            UPDATE webos_inference.lane_ticket t SET {change}
            FROM gate
            WHERE gate.epoch=t.epoch AND gate.lease_until>gate.instant
              AND t.deadline>gate.instant AND {condition}
        """, params).rowcount)

    def start(self, db, id, epoch, request_id, *, timeout_s):
        self._lock(db)
        return self._transition(
            db, "state='dispatched',request_id=%(request)s,timeout_s=%(timeout)s",
            "t.id=%(ticket)s AND t.epoch=%(epoch)s AND t.state='claimed'",
            dict(request=request_id, timeout=timeout_s, ticket=id, epoch=epoch),
        )

    def authorize(self, db, request_id):
        self._lock(db)
        return self._transition(
            db, "state='running',authorized=gate.instant",
            "t.request_id=%(request)s AND t.state='dispatched'", dict(request=request_id),
        )

    def finish(self, db, id, epoch, state):
        self._lock(db)
        if state not in ("done", "failed", "cancelled", "tier_busy", "unknown"):
            raise ValueError("invalid outcome")
        return bool(db.execute("""UPDATE webos_inference.lane_ticket SET state=%(state)s
            WHERE id=%(id)s AND epoch=%(epoch)s AND (
                (state='running' AND %(state)s <> 'tier_busy') OR
                (state='dispatched' AND %(state)s <> 'done') OR
                (state='claimed' AND %(state)s IN ('failed','tier_busy'))
            ) AND (%(state)s <> 'tier_busy' OR is_public)""",
            dict(id=id, epoch=epoch, state=state)).rowcount)

    def reconcile(self, db, id, request_id, state):
        self._lock(db)
        if state not in ("done", "failed", "cancelled", "expired"):
            raise ValueError("invalid reconciled outcome")
        return bool(db.execute("""UPDATE webos_inference.lane_ticket SET state=%s
            WHERE id=%s AND request_id=%s AND state='unknown'
            AND (%s <> 'expired' OR authorized IS NULL)
            AND (%s <> 'done' OR authorized IS NOT NULL)""",
            (state, id, request_id, state, state)).rowcount)
