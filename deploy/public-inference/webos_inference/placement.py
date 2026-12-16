"""Record the physical group chosen by the router for a user's QCodex turn."""
from uuid import UUID

from .store import InferenceError


def uuid_value(value):
    if value is None:
        return None
    try:
        return UUID(value)
    except (ValueError, TypeError, AttributeError):
        raise InferenceError(400, "invalid_placement", "Expected a thread or turn UUID.") from None


def record(store, row, group, worker, thread, turn):
    with store.transaction() as db:
        db.execute("""
            UPDATE request SET worker_group=%s, worker_deployment=%s, codex_thread=%s, codex_turn=%s
            WHERE id=%s AND owner=%s AND status='running'
            """, (group, worker, thread, turn, row["id"], row["owner"]))


def last_completed(store, owner, thread, turn):
    with store.transaction() as db:
        row = db.execute("""
            SELECT worker_group, id::text AS request_id, codex_turn::text AS turn_id FROM request
            WHERE owner=%s AND codex_thread=%s AND status='completed' AND worker_group IS NOT NULL
              AND (%s::uuid IS NULL OR codex_turn=%s)
            ORDER BY started_at DESC, id DESC LIMIT 1
            """, (owner, thread, turn, turn)).fetchone()
    if row is None:
        raise InferenceError(404, "placement_unknown", "No completed worker placement was recorded for this thread.")
    return row
