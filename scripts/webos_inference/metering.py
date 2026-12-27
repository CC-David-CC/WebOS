"""Authorize measured inference at the worker, before it starts computing."""
import hashlib
import hmac
import json
import re
from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb

from .store import InferenceError


PREFIX = "pcc-meter-v2."
COUNTERS = ("resident", "host_ram", "local_disk", "evaluated", "accepted")
TERMINAL = {"completed", "cancelled", "tier_busy", "failed", "interrupted"}


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sign(key, purpose, value):
    return hmac.new(key, encode([purpose, value]), hashlib.sha256).hexdigest()


def invalid(message):
    return InferenceError(409, "usage_conflict", message)


LONG_CONTEXT = frozenset(['qwen4-r730-gpu', 'qwen4-llm-49-gpu', 'qwen4-llm-60-gpu'])


def input_window(group):
    return 800000 if group in LONG_CONTEXT else 400000


def counter(value, high):
    if type(value) is not int or not 0 <= value <= high:
        raise invalid("Invalid worker token count.")
    return value


def uuid_arg(value):
    try:
        return UUID(value)
    except (AttributeError, TypeError, ValueError):
        raise invalid("Invalid worker request reference.") from None


def record_diagnostic(db, job, reason, payload, digest, signature):
    # Keep a signed message's digest and the accounting fields only. A retry of
    # the same observation is idempotent, even after settlement.
    evidence = {k:payload[k] for k in ("slot","execution","native_request","native_instance","outcome","single_leg","final_counts","execution_retired")
                if k in payload and isinstance(payload[k],(str,bool)) and len(str(payload[k])) <= 128}
    counts = payload.get("counters")
    if isinstance(counts, dict):
        evidence["counters"] = {k:counts[k] for k in (*COUNTERS,"unknown") if type(counts.get(k)) is int}
    db.execute("INSERT INTO meter_diagnostic(request_id,reason,receipt_hash,receipt_signature,evidence) "
               "VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
               (job,reason,digest,signature,Jsonb(evidence)))
    return {"acknowledged":True,"review":reason}


def reported_output(receipt):
    """Reconstruct the server's output budget from a signed worker receipt.

    A forced tool opening or a reasoning wrap can resume an intact prefix.
    The server counts its own inserted tokens and any dropped stop in usage.
    Only engine tokens retained in the output are billable. No other retry
    or replacement may use this evidence.
    """
    accepted = receipt["counters"]["accepted"]
    if "append_only" not in receipt:
        return accepted if receipt.get("single_leg") is True else None
    proof = receipt["append_only"]
    if (receipt.get("single_leg") is not False or not isinstance(proof, dict)
            or set(proof) != {"v", "steps", "tail", "reported"}
            or type(proof["v"]) is not int or proof["v"] != 1
            or not isinstance(proof["steps"], list) or not 1 <= len(proof["steps"]) <= 3
            or type(proof["tail"]) is not int or not 0 <= proof["tail"] <= 400000
            or type(proof["reported"]) is not int or not 1 <= proof["reported"] <= 400000):
        return None
    kept = proof["tail"]
    excluded = 0
    for step in proof["steps"]:
        if (not isinstance(step, dict) or set(step) != {"kind", "kept", "inserted", "dropped"}
                or step["kind"] not in ("tool_choice", "budget")
                or any(type(step[k]) is not int or not 0 <= step[k] <= 400000
                       for k in ("kept", "inserted", "dropped"))
                or not step["inserted"] or step["dropped"] > 1
                or (step["dropped"] and step["kind"] != "tool_choice")):
            return None
        kept += step["kept"]
        excluded += step["inserted"] + step["dropped"]
    if kept != accepted or kept + excluded != proof["reported"]:
        return None
    return proof["reported"]


def contradicts_worker_checkpoint(db, job, receipt):
    """A final receipt must cover work already witnessed on this execution."""
    rows = db.execute("""
        SELECT d.evidence, m.max_input, m.max_output
        FROM meter_diagnostic d JOIN meter m USING (request_id)
        WHERE d.request_id=%s AND d.reason='unclassified'
          AND d.evidence @> '{"outcome":"interrupted","single_leg":true,
                               "final_counts":false,"counters":{"unknown":0}}'::jsonb
        """, (job,))
    for row in rows:
        checkpoint = row["evidence"]
        identity = ("native_instance", "native_request")
        counts = checkpoint["counters"]
        # Unclassified diagnostics also contain incomplete or over-limit observations.
        # Only an identified checkpoint with valid counts establishes a lower bound.
        if (not all(isinstance(checkpoint.get(k), str) and checkpoint[k] for k in identity)
                or not all(type(counts.get(k)) is int and counts[k] >= 0 for k in COUNTERS)
                or not any(counts[k] for k in COUNTERS)
                or sum(counts[k] for k in COUNTERS[:4]) > row["max_input"]
                or counts["accepted"] > row["max_output"]):
            continue
        if (any(checkpoint[k] != receipt.get(k) for k in identity)
                or any(counts[k] > receipt["counters"][k] for k in COUNTERS)):
            return True
    return False


class CeilingExceeded(Exception):
    """Abort the reservation savepoint before authorizing the worker."""


def request_ceiling(body, metered_models):
    if not isinstance(body, dict) or "webos_max_cc" not in body:
        return None
    limit = body["webos_max_cc"]
    if (type(limit) is not int or not 1 <= limit <= 2400000 or
            not isinstance(body.get("model"), str) or body["model"] not in metered_models):
        raise invalid("webos_max_cc requires a metered model and an integer from 1 to 2400000.")
    return limit


class Metering:
    def __init__(self, tariff, dispatch_key, slots):
        if not tariff or len(dispatch_key) < 32 or not slots:
            raise ValueError("Incomplete inference meter configuration")
        self.tariff, self.dispatch_key, self.slots = tariff, dispatch_key, slots
        if any(not group or len(secret) < 32 for group, secret in slots.values()):
            raise ValueError("Invalid worker meter identity")

    def binding(self, request, max_output, inner):
        fields = [str(request), max_output, inner]
        return f"{PREFIX}{request}.{max_output}.{sign(self.dispatch_key, 'run-v2', fields)}.{inner}"

    def authenticated(self, operation, payload, signature):
        if not isinstance(payload, dict):
            raise invalid("Invalid worker usage event.")
        slot = payload.get("slot")
        entry = self.slots.get(slot) if isinstance(slot, str) else None
        if not entry or not isinstance(signature, str) or not re.fullmatch("[0-9a-f]{64}", signature):
            raise InferenceError(401, "worker_credential", "Invalid worker credential.")
        group, secret = entry
        if not hmac.compare_digest(sign(secret, operation, payload), signature):
            raise InferenceError(401, "worker_credential", "Invalid worker credential.")
        return group

    @staticmethod
    def order(db, request_id, tariff, groups, outputs, thread=None, turn=None, goal=None, client_ceiling=None):
        db.execute("INSERT INTO meter_order(request_id,tariff,max_output,codex_goal) VALUES (%s,%s,%s,%s)",
                   (request_id, tariff, outputs, goal))
        if client_ceiling is not None:
            db.execute("UPDATE meter_order SET client_ceiling=%s WHERE request_id=%s", (client_ceiling,request_id))
        if thread is not None:
            db.execute("UPDATE request SET codex_thread=%s,codex_turn=%s WHERE id=%s",(thread,turn,request_id))
        db.execute("INSERT INTO meter_eligible(request_id,tariff,worker_group) SELECT %s,%s,unnest(%s::text[])",
                   (request_id, tariff, sorted(groups)))

    @staticmethod
    def lock(db, job):
        # All worker callbacks, cancel, and recovery take the request lock first.
        request = db.execute("SELECT id,owner,status,cc,input_tokens,output_tokens,codex_thread FROM request "
                             "WHERE id=%s FOR UPDATE", (job,)).fetchone()
        order = db.execute("SELECT * FROM meter_order WHERE request_id=%s FOR UPDATE", (job,)).fetchone()
        if not request or not order:
            raise InferenceError(404, "usage_unknown", "Unknown metered request.")
        return request, order

    def cache_scope(self, owner, thread, slot):
        return sign(self.dispatch_key, "auto-chat-v1", [owner, str(thread), slot])

    def event(self, store, operation, payload, signature):
        group = self.authenticated(operation, payload, signature)
        job, execution = uuid_arg(payload.get("request")), uuid_arg(payload.get("execution"))
        slot = payload["slot"]
        with store.transaction() as db:
            request, order = self.lock(db, job)
            if operation == "authorize":
                grant = self.authorize(db, request, order, group, slot, execution, payload)
                if grant["granted"] and request["codex_thread"] and slot in getattr(self, "cache_slots", ()):
                    grant["cache_scope"] = self.cache_scope(request["owner"], request["codex_thread"], slot)
                return grant
            if operation != "receipt":
                raise invalid("Unknown meter operation.")
            if (order["worker_group"], order["worker_slot"], order["execution"]) != (group, slot, execution):
                raise invalid("Receipt does not match the granted execution.")
            digest = hashlib.sha256(encode(payload)).digest()
            credential = bytes.fromhex(signature)
            counts = payload.get("counters")
            if (not isinstance(counts, dict) or set(counts) != {*COUNTERS, "unknown"} or
                    any(type(counts[k]) is not int or not 0 <= counts[k] <= (400000 if k == "accepted" else input_window(group))
                        for k in (*COUNTERS,"unknown"))):
                return record_diagnostic(db,job,"counter_shape",payload,digest,credential)
            identified = all(isinstance(payload.get(k),str) and 0 < len(payload[k]) <= 128
                             for k in ("native_instance","native_request"))
            retired = (payload.get("execution_retired") is True and payload.get("outcome") == "interrupted"
                       and payload.get("final_counts") is False
                       and isinstance(payload.get("native_instance"), str) and 0 < len(payload["native_instance"]) <= 128
                       and (identified or not any(counts.values())))
            reported = reported_output(payload)
            if not retired and ("execution_retired" in payload or counts["unknown"] or reported is None or
                    payload.get("final_counts",True) is not True or (any(counts.values()) and not identified) or
                    payload.get("outcome") not in ("stop","length","tool_calls","cancelled","failed","interrupted")):
                review = record_diagnostic(db,job,"unclassified",payload,digest,credential)
                saved = order.get("receipt")
                if payload.get("final_counts") is False and saved and contradicts_worker_checkpoint(db, job, saved):
                    review = record_diagnostic(db, job, "conflicting_receipt", saved,
                                               order["receipt_hash"], order["receipt_signature"])
                    if order["settled_at"] is None:
                        # Keep the disputed receipt in diagnostics. A corrected final
                        # receipt can now settle the outstanding reservation.
                        db.execute("UPDATE meter_order SET receipt=NULL,receipt_hash=NULL,receipt_signature=NULL "
                                   "WHERE request_id=%s", (job,))
                return review
            quote = db.execute("SELECT max_input,max_output FROM meter WHERE request_id=%s", (job,)).fetchone()
            if (sum(counts[k] for k in COUNTERS[:4]) + counts["unknown"] > quote["max_input"]
                    or counts["accepted"] > quote["max_output"]
                    or (reported is not None and reported > quote["max_output"])):
                return record_diagnostic(db,job,"limit_mismatch",payload,digest,credential)
            # A final receipt that arrived before recovery is still usable. A
            # delayed retirement notice cannot undo a payment or downgrade it.
            if retired and order["receipt"] and not order["receipt"].get("execution_retired"):
                return record_diagnostic(db, job, "unclassified", payload, digest, credential)
            if ((order["receipt_hash"] is not None and order["receipt_hash"] != digest)
                    or (not retired and contradicts_worker_checkpoint(db, job, payload))):
                return record_diagnostic(db,job,"conflicting_receipt",payload,digest,credential)
            if order["receipt"] is None:
                db.execute("UPDATE meter_order SET receipt=%s,receipt_hash=%s,receipt_signature=%s WHERE request_id=%s",
                           (Jsonb(payload), digest, credential, job))
            self.reconcile(db, job)
            return {"acknowledged": True}

    @staticmethod
    def authorize(db, request, order, group, slot, execution, payload):
        job = request["id"]
        inputs, outputs = counter(payload.get("inputs"), input_window(group)), counter(payload.get("outputs"), 400000)
        if outputs == 0 or outputs > order["max_output"] or inputs + outputs > input_window(group):
            raise invalid("Invalid worker spending limit.")
        if request["status"] != "running" or order["terminal"] is not None or not request["owner"]:
            raise invalid("Request is no longer available for execution.")
        groups = [r["worker_group"] for r in db.execute(
            "SELECT worker_group FROM meter_eligible WHERE request_id=%s ORDER BY worker_group", (job,))]
        if group not in groups:
            raise invalid("Worker is outside the request's eligible groups.")
        if order["execution"] is not None:
            if (order["worker_group"],order["worker_slot"],order["execution"]) != (group,slot,execution):
                raise invalid("Another execution owns this request.")
            quote = db.execute("SELECT max_input,max_output,ceiling FROM meter WHERE request_id=%s", (job,)).fetchone()
            if (inputs,outputs) != (quote["max_input"],order.get("requested_output") or quote["max_output"]):
                raise invalid("The granted token limits cannot change.")
            return {"granted":True, "ceiling_cc":quote["ceiling"], "granted_outputs":quote["max_output"]}
        try:
            with db.transaction():
                db.execute("UPDATE meter_order SET requested_output=%s WHERE request_id=%s",(outputs,job))
                price = db.execute("SELECT reserve_meter(%s,%s,%s,%s,%s) AS ceiling",
                                   (job,order["tariff"],groups,inputs,outputs)).fetchone()["ceiling"]
                if order.get("client_ceiling") is not None and price > order["client_ceiling"]:
                    raise CeilingExceeded
        except (CeilingExceeded, psycopg.Error) as exc:
            if not isinstance(exc, CeilingExceeded) and exc.sqlstate != "P4803":
                raise
            db.execute("UPDATE request SET status='insufficient_cc' WHERE id=%s", (job,))
            db.execute("UPDATE meter_order SET settled_at=now() WHERE request_id=%s", (job,))
            return {"granted":False, "reason":"insufficient_cc"}
        db.execute("UPDATE meter_order SET worker_group=%s,worker_slot=%s,execution=%s WHERE request_id=%s",
                   (group,slot,execution,job))
        grant = db.execute("SELECT max_output FROM meter WHERE request_id=%s",(job,)).fetchone()["max_output"]
        if not 1 <= grant <= outputs:
            raise invalid("Invalid output allowance.")
        return {"granted":True,"ceiling_cc":price,"granted_outputs":grant}

    @staticmethod
    def finish(db, job, terminal):
        request, order = Metering.lock(db, job)
        if order["settled_at"] is not None:
            return
        terminal = "completed" if request["status"] == "generated" else terminal
        if terminal not in TERMINAL:
            raise invalid("Invalid terminal outcome.")
        db.execute("UPDATE meter_order SET terminal=coalesce(terminal,%s) WHERE request_id=%s",(terminal,job))
        Metering.reconcile(db, job)

    @staticmethod
    def reconcile(db, job):
        request, order = Metering.lock(db, job)
        terminal, receipt = order["terminal"], order["receipt"]
        if not terminal or order["settled_at"] is not None:
            return
        if order["execution"] is None:
            if terminal == "completed":
                raise invalid("A completed metered request requires a worker grant.")
            db.execute("UPDATE request SET status=%s WHERE id=%s", (terminal,job))
        elif receipt is None:
            return
        else:
            counts = [receipt["counters"][k] for k in COUNTERS]
            retired = receipt.get("execution_retired") is True
            if terminal == "completed" and not retired:
                if (receipt["outcome"] not in {"stop","length","tool_calls"}
                        or (sum(counts[:4]), reported_output(receipt)) != (request["input_tokens"], request["output_tokens"])):
                    record_diagnostic(db,job,"completion_mismatch",receipt,order["receipt_hash"],
                                      order["receipt_signature"])
                    return
            if retired:
                # The slot signed that its process ended without a final
                # record. Retain that evidence and release the entire hold.
                worker, proof, counts = order["worker_group"], order["receipt_hash"], [0]*len(COUNTERS)
            elif terminal in {"completed","cancelled"}:
                worker, proof = order["worker_group"], order["receipt_hash"]
            else:
                # Keep the signed diagnostic in meter_order. An undelivered
                # failed result has no customer charge.
                worker, proof, counts = None, None, [0]*len(COUNTERS)
            db.execute("SELECT settle_meter(%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                       (job,terminal,worker,proof,*counts))
        db.execute("UPDATE meter_order SET settled_at=now() WHERE request_id=%s", (job,))


def _include_assessments(row):
    """Preserve the existing JSON contract for entirely worker-settled usage."""
    if not row["assessments"]:
        for field in ("assessments", "assessed_cc", "unknown", "waivers", "assessment_reviews"):
            row.pop(field)
    return row


def goal_usage(store, owner, goal, thread=None, turn=None):
    """Report verified work and actual charges, including work waived after a service failure."""
    with store.transaction() as db:
        if goal is None:
            row = db.execute("""
                SELECT DISTINCT o.codex_goal FROM meter_order o JOIN request r ON r.id=o.request_id
                WHERE r.owner=%s AND r.codex_thread=%s AND r.codex_turn=%s AND o.codex_goal IS NOT NULL
                LIMIT 2
                """,(owner,thread,turn)).fetchall()
            if len(row)!=1:
                raise InferenceError(404,"goal_usage_unknown","No unique goal receipt is available for this turn.")
            goal = row[0]["codex_goal"]
        row = db.execute("""
            SELECT o.codex_goal::text AS goal, count(*) AS requests,
                   count(*) FILTER (WHERE o.settled_at IS NULL) AS pending,
                   coalesce(sum(r.cc) FILTER (WHERE o.settled_at IS NOT NULL),0)::bigint AS cc,
                   count(a.request_id) AS assessments,
                   coalesce(sum(a.cc),0)::bigint AS assessed_cc,
                   coalesce(sum(a.unknown_tokens),0)::bigint AS unknown,
                   count(*) FILTER (WHERE a.policy='waive_v1') AS waivers,
                   count(*) FILTER (WHERE a.review_required) AS assessment_reviews,
                   coalesce(sum(coalesce(verified.resident,m.resident)),0)::bigint AS resident,
                   coalesce(sum(coalesce(verified.host_ram,m.host_ram)),0)::bigint AS host_ram,
                   coalesce(sum(coalesce(verified.local_disk,m.local_disk)),0)::bigint AS local_disk,
                   coalesce(sum(coalesce(verified.evaluated,m.evaluated)),0)::bigint AS evaluated,
                   coalesce(sum(coalesce(verified.accepted,m.accepted)),0)::bigint AS accepted
            FROM meter_order o JOIN request r ON r.id=o.request_id
            LEFT JOIN meter m ON m.request_id=r.id AND o.settled_at IS NOT NULL
            LEFT JOIN assessed_usage a ON a.request_id=m.assessment_request
            LEFT JOIN LATERAL jsonb_to_record(o.receipt->'counters') AS verified(
                resident integer, host_ram integer, local_disk integer, evaluated integer, accepted integer
            ) ON o.settled_at IS NOT NULL AND a.request_id IS NULL AND NOT (o.receipt @> '{"execution_retired":true}')
            WHERE r.owner=%s AND o.codex_goal=%s GROUP BY o.codex_goal
            """,(owner,goal)).fetchone()
        if row is None:
            raise InferenceError(404,"goal_usage_unknown","No usage was recorded for this goal.")
        return _include_assessments(row)


def turn_usage(store, owner, thread, turn):
    """Sum only this owner's requests for a single turn, including any tool rounds."""
    with store.transaction() as db:
        row = db.execute("""
            SELECT count(*) AS requests,
                   count(*) FILTER (WHERE o.settled_at IS NOT NULL AND r.status='completed') AS completed,
                   count(*) FILTER (WHERE o.settled_at IS NULL) AS pending,
                   array_agg(DISTINCT coalesce(o.worker_group, r.model)) AS workers,
                   round(1000 * extract(epoch from max(o.settled_at)-min(r.started_at)))::bigint AS elapsed_ms,
                   coalesce(sum(r.cc) FILTER (WHERE o.settled_at IS NOT NULL),0)::bigint AS cc,
                   count(a.request_id) AS assessments,
                   coalesce(sum(a.cc),0)::bigint AS assessed_cc,
                   coalesce(sum(a.unknown_tokens),0)::bigint AS unknown,
                   count(*) FILTER (WHERE a.policy='waive_v1') AS waivers,
                   count(*) FILTER (WHERE a.review_required) AS assessment_reviews,
                   coalesce(sum(coalesce(verified.resident,m.resident)),0)::bigint AS resident,
                   coalesce(sum(coalesce(verified.host_ram,m.host_ram)),0)::bigint AS host_ram,
                   coalesce(sum(coalesce(verified.local_disk,m.local_disk)),0)::bigint AS local_disk,
                   coalesce(sum(coalesce(verified.evaluated,m.evaluated)),0)::bigint AS evaluated,
                   coalesce(sum(coalesce(verified.accepted,m.accepted)),0)::bigint AS accepted
            FROM request r JOIN meter_order o ON r.id=o.request_id
            LEFT JOIN meter m ON m.request_id=r.id AND o.settled_at IS NOT NULL
            LEFT JOIN assessed_usage a ON a.request_id=m.assessment_request
            LEFT JOIN LATERAL jsonb_to_record(o.receipt->'counters') AS verified(
                resident integer, host_ram integer, local_disk integer, evaluated integer, accepted integer
            ) ON o.settled_at IS NOT NULL AND a.request_id IS NULL AND NOT (o.receipt @> '{"execution_retired":true}')
            WHERE r.owner=%s AND r.codex_thread=%s AND r.codex_turn=%s
            """, (owner, thread, turn)).fetchone()
    if not row["requests"]:
        raise InferenceError(404, "turn_usage_unknown", "No receipt is available for this turn.")
    if row["pending"]:
        row["elapsed_ms"] = None
    return dict(_include_assessments(row), scope="turn", thread=str(thread), turn=str(turn))
