"""Bind a single paid child request to an exact turn. No automatic next step."""

import asyncio
import json
import time
import uuid

from psycopg.types.json import Jsonb

from . import continuations, placement, transfers
from .store import InferenceError


def conflict():
    return InferenceError(
        409, "job_changed", "The selected turn or job changed. Check /jobs and /cache."
    )


def select(store, key, job):
    with store.transaction() as db:
        return db.execute(
            """
            SELECT j.*, j.expires<=now() AS expired, r.codex_turn AS sent_turn, r.status AS outcome
            FROM fleet_job j LEFT JOIN request r ON r.id=j.request_id
            WHERE j.key_id=%s AND j.owner=%s AND j.job=%s
        """,
            (key["id"], key["owner"], job),
        ).fetchone()


def busy(store, owner, parent):
    with store.transaction() as db:
        return bool(
            db.execute(
                """
            SELECT 1 FROM fleet_job j LEFT JOIN request r ON r.id=j.request_id
            WHERE j.owner=%s AND j.parent=%s AND NOT j.cancelled AND
              ((j.request_id IS NULL AND j.expires>now()) OR r.status IN ('running','generated')) LIMIT 1
        """,
                (owner, parent),
            ).fetchone()
        )


def register(store, key, job, parent, anchor, kind, target, snapshot, expiry):
    with store.transaction() as db:
        store.lock_account(db, key["owner"])
        # Bound both the number and lifetime of unclaimed generations.
        count = db.execute(
            """
            SELECT count(*) AS n FROM fleet_job WHERE owner=%s AND NOT cancelled
              AND request_id IS NULL AND expires>now()
        """,
            (key["owner"],),
        ).fetchone()["n"]
        if count >= 4:
            raise InferenceError(429, "job_limit", "Finish or cancel a waiting job first.")
        if not db.execute(
            """
            INSERT INTO fleet_job(owner,key_id,job,parent,anchor,target,kind,snapshot,expires)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,to_timestamp(%s)) ON CONFLICT DO NOTHING RETURNING job
        """,
            (
                key["owner"],
                key["id"],
                job,
                parent,
                anchor,
                target,
                kind,
                Jsonb(snapshot) if snapshot else None,
                expiry,
            ),
        ).fetchone():
            raise conflict()


def receipt(store, key, parent, job):
    with store.transaction() as db:
        rows = db.execute(
            """
            SELECT j.job::text,j.anchor::text,j.target,j.kind,j.created_at,
                   CASE WHEN j.cancelled THEN 'cancelled' WHEN r.status IS NOT NULL THEN r.status
                        WHEN j.expires<=now() THEN 'expired' ELSE 'waiting' END AS status,
                   r.codex_turn::text AS turn,coalesce(r.cc,0) AS charged_cc,
                   m.resident,m.host_ram,m.local_disk,m.evaluated,m.accepted,
                   CASE WHEN %s AND r.status='completed' THEN r.response#>>'{choices,0,message,content}' END AS answer
            FROM fleet_job j LEFT JOIN request r ON r.id=j.request_id
            LEFT JOIN meter m ON m.request_id=r.id
            WHERE j.key_id=%s AND j.owner=%s AND j.parent=%s AND (%s::uuid IS NULL OR j.job=%s)
            ORDER BY j.created_at DESC LIMIT 40
        """,
            (bool(job), key["id"], key["owner"], parent, job, job),
        ).fetchall()
        copies = db.execute(
            """
            SELECT m.job::text,c.turn::text AS anchor,m.target_host AS target,'copy' AS kind,
                   m.started_at AS created_at,m.status,CASE WHEN m.status='posted' THEN m.cc ELSE 0 END AS charged_cc
            FROM checkpoint_move m JOIN checkpoint_route c USING(job)
            WHERE m.key_id=%s AND m.owner=%s AND c.thread=%s AND (%s::uuid IS NULL OR m.job=%s)
            ORDER BY m.started_at DESC LIMIT 40
        """,
            (key["id"], key["owner"], parent, job, job),
        ).fetchall()
    rows = sorted(rows + copies, key=lambda r: r["created_at"], reverse=True)[:40]
    for row in rows:
        row["created_at"] = row["created_at"].isoformat()
    if job and not rows:
        raise InferenceError(404, "missing_job", "No job for this key and thread.")
    return rows[0] if job else {"jobs": rows}


def close(store, key, job, cancel):
    with store.transaction() as db:
        return db.execute(
            """
            UPDATE fleet_job SET snapshot=NULL,cancelled=cancelled OR %s
            WHERE key_id=%s AND owner=%s AND job=%s AND (NOT %s OR request_id IS NULL) RETURNING job
        """,
            (cancel, key["id"], key["owner"], job, cancel),
        ).fetchone()


async def release(api, key, job, snapshot, cancel=False):
    if not await asyncio.to_thread(close, api.store, key, job, cancel):
        return False
    if snapshot:
        try:
            await transfers.control(api, snapshot["reader"], "unpin", snapshot["pin"])
        except InferenceError:
            pass  # Local expiry and cleanup remain authoritative if the worker went away.
    return True


async def start(api, key, parent, job, anchor, kind, target):
    if (
        not anchor
        or parent == job
        or kind not in ("gpu", "cpu", "warm", "btw")
        or not isinstance(target, str)
        or target not in api.metered_models
        or target.endswith("-gpu") != (kind == "gpu")
    ):
        raise conflict()
    api.require_enabled(target)
    snapshot = None
    expiry = int(time.time()) + 1800
    if kind != "gpu":
        reader = transfers.group(api, target)
        quote, slot, version = await continuations.quote(api, key["owner"], parent, target=target)
        if quote["turn"] != str(anchor):
            raise conflict()
        profile = api.transfer_profiles[target]
        if slot.startswith("import/"):
            if api.transfer_owners and key["owner"] not in api.transfer_owners:
                raise conflict()
            remote = await transfers.available(api, key["owner"], parent, anchor, target)
            if not remote or transfers.identity(remote) != slot:
                raise conflict()
            profile = remote["profile"]
        pin = dict(
            job=str(uuid.uuid4()),
            scope=api.meter.cache_scope(key["owner"], parent, slot),
            tokens=quote["saved_tokens"],
            version=version,
            bytes=int(version.rsplit("-", 1)[1]),
            profile=profile,
            expires=expiry,
        )
        snapshot = dict(reader=reader, pin=pin, quote=quote, slot=slot, version=version)
    await asyncio.to_thread(
        register, api.store, key, job, parent, anchor, kind, target, snapshot, expiry
    )
    if snapshot:
        try:
            result = await transfers.control(api, reader, "pin", pin)
            if result.get("protected") is not True:
                raise conflict()
        except BaseException:
            await release(api, key, job, snapshot, True)
            raise


async def command(api, key, data):
    parent = placement.uuid_value(data.get("thread"))
    action = data["action"]
    fields = {"thread", "action"}
    if action != "jobs":
        fields.add("job")
    if action == "begin-job":
        fields.update(("turn", "kind", "target"))
    job = placement.uuid_value(data.get("job"))
    if not parent or set(data) != fields or (action != "jobs" and not job):
        raise conflict()
    if action == "begin-job":
        await start(
            api, key, parent, job, placement.uuid_value(data["turn"]), data["kind"], data["target"]
        )
    if action == "cancel-job":
        row = await asyncio.to_thread(select, api.store, key, job)
        if not row or row["parent"] != parent:
            raise conflict()
        work = api.fleet_tasks.get((key["id"], job))
        if work and not work.done():
            work.cancel()
            await asyncio.gather(work, return_exceptions=True)
        elif not row["request_id"]:
            await release(api, key, job, row["snapshot"], True)
    return await asyncio.to_thread(receipt, api.store, key, parent, job)


async def binding(api, key, thread, parent, payload, prepare, turn=None):
    if not api.fleet_enabled or not thread:
        return None
    job = await asyncio.to_thread(select, api.store, key, thread)
    if not job:
        return None
    # A completed side chat can be reopened through /resume. An explicit new
    # turn incurs normal metering. Replaying the original never buys a new job.
    if (
        job["kind"] in ("gpu", "cpu")
        and job.get("outcome") == "completed"
        and not prepare
        and turn
        and job.get("sent_turn")
        and turn != job["sent_turn"]
    ):
        return None
    if (
        job["parent"] != parent
        or job["target"] != payload["model"]
        or job["cancelled"]
        or job["expired"]
        or job["request_id"]
        or prepare != (job["kind"] == "btw")
    ):
        raise conflict()
    if job["kind"] == "gpu":
        for field in ("tools", "tool_choice", "parallel_tool_calls"):
            payload.pop(field, None)
    return job


def collect_reply(job, payload):
    # Normalize before signing the CPU request. Changing even the stream
    # flag afterwards would invalidate the reader's authorization.
    job["streaming"] = payload.get("stream", False)
    payload.pop("stream_options", None)
    payload["stream"] = False


async def run(api, request, key, job, row, payload, include_usage):
    # Always collect a complete reply before streaming it to the original caller.
    streaming = job["streaming"]
    row["_fleet"] = True
    ident = (key["id"], job["job"])
    work = asyncio.create_task(api.generate(request, row, payload, include_usage))
    api.fleet_tasks[ident] = work
    try:
        response = await work
    except asyncio.CancelledError:
        await asyncio.to_thread(api.store.finish, row, "cancelled")
        raise conflict() from None
    finally:
        api.fleet_tasks.pop(ident, None)
        await release(api, key, job["job"], job["snapshot"])
    if streaming and response.status == 200:
        return await api.replay(
            request,
            dict(row, status="completed", response=json.loads(response.body)),
            True,
            include_usage,
        )
    return response
