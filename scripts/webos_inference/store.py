"""Persist API keys, transcripts and CC charges in the same database."""

import hashlib
import hmac
import re
import secrets
import uuid
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


KEY = re.compile(r"ccapi_([a-f0-9]{32})_[A-Za-z0-9_-]{43}")
ACCOUNT_CONCURRENCY = 4


class InferenceError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code


def unavailable():
    return InferenceError(503, "service_unavailable", "The inference API is temporarily unavailable.")


def identifier(value):
    try:
        return uuid.UUID(value)
    except (AttributeError, ValueError, TypeError):
        raise InferenceError(400, "invalid_id", "Invalid identifier.") from None


class Store:
    def __init__(self, service):
        self.service = service
        self._has_meter_schema = None

    def has_meter_schema(self, db):
        if self._has_meter_schema is None:
            self._has_meter_schema = db.execute(
                "SELECT to_regclass('webos_inference.meter_order') IS NOT NULL AS present"
            ).fetchone()["present"]
        return self._has_meter_schema

    def connect(self):
        return psycopg.connect(service=self.service, row_factory=dict_row, connect_timeout=4,
                               options="-c search_path=webos_inference,pg_catalog "
                                       "-c lock_timeout=5000 -c statement_timeout=15000")

    def active_tariff(self):
        with self.transaction() as db:
            if not db.execute("SELECT to_regclass('webos_inference.public_billing_policy')").fetchone()["to_regclass"]:
                return None
            return db.execute("SELECT active_tariff FROM public_billing_policy WHERE singleton").fetchone()["active_tariff"]

    @contextmanager
    def transaction(self):
        try:
            with self.connect() as db:
                yield db
        except psycopg.Error:
            raise unavailable() from None

    @staticmethod
    def charge(db, action, row, price=None, label=None):
        db.execute("SELECT webos_ledger.compute_charge(%s,%s,%s,%s,%s)",
                   (action, row["id"], row["owner"], price, label))

    @staticmethod
    def lock_account(db, owner):
        db.execute("SELECT pg_advisory_xact_lock(116289, hashtext(%s))", (owner,))

    def authenticate(self, token):
        match = KEY.fullmatch(token)
        if match:
            with self.transaction() as db:
                row = db.execute("""
                    SELECT k.id, k.owner, k.label, k.verifier FROM api_key k
                    JOIN webos_identity.account a ON a.subject=k.owner
                    WHERE k.id=%s AND k.revoked_at IS NULL AND NOT a.disabled
                    """, (uuid.UUID(hex=match[1]),)).fetchone()
                if row and hmac.compare_digest(row.pop("verifier"), hashlib.sha256(token.encode()).digest()):
                    return row
        raise InferenceError(401, "invalid_api_key", "Invalid or revoked API key.")

    def admit(self, key, model, messages, chars, retry_key, fingerprint, client_ip=None, meter_order=None):
        row = dict(id=uuid.uuid4(), owner=key["owner"])
        with self.transaction() as db:
            self.lock_account(db, row["owner"])
            if not db.execute("SELECT id FROM api_key WHERE id=%s AND revoked_at IS NULL FOR SHARE",
                              (key["id"],)).fetchone():
                raise InferenceError(401, "invalid_api_key", "Invalid or revoked API key.")
            if retry_key:
                previous = db.execute("""
                    SELECT id, status, response, fingerprint FROM request WHERE key_id=%s AND retry_key=%s
                    ORDER BY (status <> 'tier_busy') DESC, started_at DESC LIMIT 1
                    """, (key["id"], retry_key)).fetchone()
                if previous:
                    if not hmac.compare_digest(previous["fingerprint"], fingerprint):
                        raise InferenceError(409, "idempotency_conflict", "This retry key was used for a different request.")
                    if previous["status"] != "tier_busy":
                        previous["replay"] = True
                        return previous
            if self.has_meter_schema(db):
                active = db.execute("""
                    SELECT count(*) AS n FROM request r
                    LEFT JOIN meter_order o ON o.request_id=r.id
                    WHERE r.owner=%s AND r.status IN ('running','generated') AND o.terminal IS NULL
                """, (row["owner"],)).fetchone()["n"]
            else:
                active = db.execute("""
                    SELECT count(*) AS n FROM request WHERE owner=%s AND status IN ('running','generated')
                """, (row["owner"],)).fetchone()["n"]
            if active >= ACCOUNT_CONCURRENCY:
                raise InferenceError(429, "account_busy", "All four request slots are in use. Try again when a request finishes.")
            status = "running"
            if meter_order is None:
                try:
                    with db.transaction():
                        self.charge(db, "reserve", row, 1, "GPU LLM request")
                except psycopg.Error as error:
                    if error.sqlstate == "P4804":
                        raise InferenceError(401, "invalid_api_key", "This account is unavailable.") from None
                    if error.sqlstate != "P4803":
                        raise
                    status = "insufficient_cc"
            db.execute("""
                INSERT INTO request(id,owner,key_id,key_label,model,retry_key,fingerprint,status,messages,
                                    input_messages,input_chars,client_ip)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (row["id"], row["owner"], key["id"], key["label"], model, retry_key,
                      fingerprint, status, Jsonb(messages), len(messages), chars, client_ip))
            if meter_order is not None:
                from .metering import Metering
                Metering.order(db, row["id"], *meter_order)
        return dict(row, status=status, replay=False)

    def save_reply(self, row, response, output_chars, tokens):
        with self.transaction() as db:
            db.execute("""
                UPDATE request SET status='generated', served_model=%s,
                    response=CASE WHEN messages IS NOT NULL THEN %s END,
                    output_messages=1, output_chars=%s, input_tokens=%s, output_tokens=%s
                WHERE id=%s AND status='running'
                """, (response["model"], Jsonb(response), output_chars, *tokens, row["id"]))

    def finish(self, row, status):
        with self.transaction() as db:
            self._finish(db, row, status)

    def _finish(self, db, row, status):
        current = db.execute("SELECT status FROM request WHERE id=%s FOR UPDATE", (row["id"],)).fetchone()
        if not current:
            return
        if self.has_meter_schema(db) and db.execute("SELECT 1 FROM meter_order WHERE request_id=%s",
                                                    (row["id"],)).fetchone():
            from .metering import Metering
            Metering.finish(db, row["id"], status)
            return
        if current["status"] == "generated":
            self.charge(db, "settle", row)
            db.execute("UPDATE request SET status='completed', cc=1 WHERE id=%s", (row["id"],))
        elif current["status"] == "running" and status != "completed":
            self.charge(db, "release", row)
            db.execute("UPDATE request SET status=%s WHERE id=%s", (status, row["id"]))

    def recover(self, *, startup=False):
        with self.transaction() as db:
            states = ["running", "generated"] if startup else ["generated"]
            if self.has_meter_schema(db):
                rows = db.execute("""
                    SELECT r.id, r.owner FROM request r LEFT JOIN meter_order o ON o.request_id=r.id
                    WHERE r.status=ANY(%s) AND o.terminal IS NULL
                    ORDER BY r.id FOR UPDATE OF r SKIP LOCKED LIMIT 100
                    """, (states,)).fetchall()
                if not startup and len(rows) < 100:
                    # A worker grant locks the same request and order. Age alone never retires a grant.
                    rows.extend(db.execute("""
                        SELECT r.id, r.owner FROM request r JOIN meter_order o ON o.request_id=r.id
                        WHERE r.status='running' AND r.started_at < now() - interval '3 hours'
                          AND o.terminal IS NULL AND o.execution IS NULL
                        ORDER BY r.id FOR UPDATE OF r, o SKIP LOCKED LIMIT %s
                        """, (100 - len(rows),)).fetchall())
            else:
                rows = db.execute("""
                    SELECT id, owner FROM request WHERE status=ANY(%s)
                    ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 100
                    """, (states,)).fetchall()
            for row in rows:
                self._finish(db, row, "interrupted")
            return len(rows)

    def manage(self, owner, operation, data):
        with self.transaction() as db:
            return self._manage(db, owner, operation, data)

    def _manage(self, db, owner, operation, data):
        if operation == "create-key":
            label = data.get("label")
            if not isinstance(label, str) or not 0 < len(label.strip()) <= 80 or not label.isprintable():
                raise InferenceError(400, "invalid_label", "Enter a label of 1 to 80 printable characters.")
            self.lock_account(db, owner)
            active = db.execute("SELECT count(*) AS n FROM api_key WHERE owner=%s AND revoked_at IS NULL",
                                (owner,)).fetchone()["n"]
            if active >= 20:
                raise InferenceError(429, "key_limit", "Revoke a key before creating another.")
            key = uuid.uuid4()
            secret = f"ccapi_{key.hex}_{secrets.token_urlsafe(32)}"
            db.execute("INSERT INTO api_key (id,owner,label,verifier) VALUES (%s,%s,%s,%s)",
                       (key, owner, label.strip(), hashlib.sha256(secret.encode()).digest()))
            return {"secret": secret}
        if operation == "list-keys":
            rows = db.execute("""
                SELECT id::text, label, 'ccapi_' || left(id::text,8) AS prefix,
                       created_at::text, revoked_at::text FROM api_key WHERE owner=%s
                ORDER BY created_at DESC LIMIT 100
                """, (owner,)).fetchall()
            return {"keys": rows}
        if operation == "revoke-key":
            db.execute("UPDATE api_key SET revoked_at=now() WHERE owner=%s AND id=%s AND revoked_at IS NULL",
                       (owner, identifier(data.get("id"))))
            return {}
        if operation == "list-requests":
            cursor = identifier(data["before"]) if data.get("before") else None
            rows = db.execute("""
                SELECT id::text, key_label, model, served_model, started_at::text, status, input_messages, input_chars,
                       output_messages, output_chars, input_tokens, output_tokens, cc,
                       (messages IS NOT NULL) AS transcript FROM request
                WHERE owner=%s AND (%s::uuid IS NULL OR (started_at,id) <
                    (SELECT started_at,id FROM request WHERE owner=%s AND id=%s))
                ORDER BY started_at DESC,id DESC LIMIT 51
                """, (owner, cursor, owner, cursor)).fetchall()
            return {"requests": rows[:50], "next": rows[49]["id"] if len(rows) > 50 else None}
        if operation in ("get-transcript", "delete-transcript"):
            request_id = identifier(data.get("id"))
            if operation == "delete-transcript":
                db.execute("UPDATE request SET messages=NULL,response=NULL WHERE owner=%s AND id=%s",
                           (owner, request_id))
                return {}
            result = db.execute("SELECT messages,response FROM request WHERE owner=%s AND id=%s",
                                (owner, request_id)).fetchone()
            if result and result["messages"] is not None:
                return result
            raise InferenceError(404, "transcript_unavailable", "Transcript unavailable.")
        if operation == "delete-transcripts":
            self.lock_account(db, owner)
            db.execute("UPDATE request SET messages=NULL,response=NULL WHERE owner=%s AND messages IS NOT NULL",
                       (owner,))
            return {}
        raise InferenceError(400, "unknown_operation", "Invalid API management operation.")
