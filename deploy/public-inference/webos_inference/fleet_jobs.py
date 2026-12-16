"""Bind a single paid child request to an exact turn. No automatic next step."""

import asyncio
import json
import time
import uuid

from psycopg.types.json import Jsonb

from . import admission, continuations, placement, transfers, prefix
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
            raise InferenceError(
                429, "job_limit", "Finish or cancel a waiting job first."
            )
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
                   CASE WHEN o.settled_at IS NOT NULL AND o.receipt_signature IS NOT NULL
                        THEN o.receipt->'side_proof' END AS side_proof,
                   left(md5(o.worker_slot),8) AS slot,encode(o.receipt_hash,'hex') AS receipt_hash,
                   o.receipt->>'outcome' AS finish,
                   CASE WHEN %s AND r.status='completed' THEN r.response#>>'{choices,0,message,content}' END AS answer
            FROM fleet_job j LEFT JOIN request r ON r.id=j.request_id
            LEFT JOIN meter m ON m.request_id=r.id LEFT JOIN meter_order o ON o.request_id=r.id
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
            WHERE key_id=%s AND owner=%s AND job=%s AND (NOT %s OR (request_id IS NULL AND NOT cancelled)) RETURNING job
        """,
            (cancel, key["id"], key["owner"], job, cancel),
        ).fetchone()


async def release(api, key, job, snapshot, cancel=False):
    if not await asyncio.to_thread(close, api.store, key, job, cancel):
        return False
    if snapshot and "pin" in snapshot:
        try:
            await transfers.control(api, snapshot["reader"], "unpin", snapshot["pin"])
        except InferenceError:
            pass  # Local expiry and cleanup remain authoritative if the worker went away.
    return True


async def start(
    api, key, parent, job, anchor, kind, target, *, prepare_for=None, prepared=None
):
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
    if prepare_for is not None:
        if kind != "gpu" or not isinstance(prepare_for, str) or prepared:
            raise conflict()
        snapshot = await prefix.snapshot(api, key, parent, anchor, target, prepare_for)
    if prepared and kind != "cpu":
        raise conflict()
    if kind != "gpu":
        reader = transfers.group(api, target)
        quote, slot, version = await continuations.quote(
            api, key["owner"], parent, target=target
        )
        if quote["turn"] != str(anchor):
            raise conflict()
        profile = api.transfer_profiles[target]
        if slot.startswith("import/"):
            if api.transfer_owners and key["owner"] not in api.transfer_owners:
                raise conflict()
            remote = await transfers.available(
                api, key["owner"], parent, anchor, target
            )
            if not remote or transfers.identity(remote) != slot:
                raise conflict()
            profile = remote["profile"]
        tokens = quote["saved_tokens"]
        if prepared:
            if not slot.startswith("import/"):
                raise conflict()
            saved, expected = await prefix.use(
                api, key, parent, anchor, target, prepared, remote
            )
            slot, version, tokens = (
                transfers.identity(saved),
                saved["version"],
                saved["tokens"],
            )
        pin = dict(
            job=str(uuid.uuid4()),
            scope=api.meter.cache_scope(key["owner"], parent, slot),
            tokens=tokens,
            version=version,
            bytes=int(version.rsplit("-", 1)[1]),
            profile=profile,
            expires=expiry,
        )
        snapshot = dict(reader=reader, pin=pin, quote=quote, slot=slot, version=version)
        if prepared:
            snapshot["prepared"] = expected
    await asyncio.to_thread(
        register, api.store, key, job, parent, anchor, kind, target, snapshot, expiry
    )
    if snapshot and "pin" in snapshot:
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
    options = {}
    if action == "copy-prefix":
        fields.update(("preparation", "max_cc"))
    if action == "begin-job":
        if "prepare_for" in data:
            fields.add("prepare_for")
            if not data["prepare_for"]:
                raise conflict()
            options["prepare_for"] = data["prepare_for"]
        elif "prepared" in data:
            fields.add("prepared")
            options["prepared"] = placement.uuid_value(data["prepared"])
            if not options["prepared"]:
                raise conflict()
        fields.update(("turn", "kind", "target"))
    job = placement.uuid_value(data.get("job"))
    if not parent or set(data) != fields or (action != "jobs" and not job):
        raise conflict()
    if action == "copy-prefix":
        task = asyncio.create_task(
            prefix.deliver(
                api,
                key,
                parent,
                placement.uuid_value(data["preparation"]),
                job,
                data["max_cc"],
            )
        )
        api.pending.add(task)
        task.add_done_callback(api.pending.discard)
        return await asyncio.shield(task)
    if action == "begin-job":
        await start(
            api,
            key,
            parent,
            job,
            placement.uuid_value(data["turn"]),
            data["kind"],
            data["target"],
            **options,
        )
    if action == "cancel-job":
        row = await asyncio.to_thread(select, api.store, key, job)
        if not row or row["parent"] != parent:
            raise conflict()
        ident = (key["id"], job)
        work = api.fleet_tasks.get(ident)
        if not work and not row["request_id"]:
            # Conditional UPDATE serializes cancellation with admission.
            # A losing UPDATE means admission may have bound the job while
            # we awaited the database, so look up the newly registered owner.
            if not await release(api, key, job, row["snapshot"], True):
                work = api.fleet_tasks.get(ident)
        if work and not work.done():
            if not work.cancelling():
                work.cancel()
            await admission.drain(work)
            if not row["request_id"]:
                # Cancellation before serve() started has no row to finish.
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
    # The app server renders the same terminal CPU fork for preparation and use.
    # Only an explicit GPU order can route that template to the source engine.
    gpu = (job.get("snapshot") or {}).get("gpu")
    if gpu:
        if payload["model"] != gpu["destination"]:
            raise conflict()
        payload["model"] = job["target"]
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
    try:
        response = await api.generate(request, row, payload, include_usage)
    except asyncio.CancelledError:
        raise conflict() from None
    finally:
        await release(api, key, job["job"], job["snapshot"])
    if streaming and response.status == 200:
        return await api.replay(
            request,
            dict(row, status="completed", response=json.loads(response.body)),
            True,
            include_usage,
        )
    return response
