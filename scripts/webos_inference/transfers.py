"""Explicit, metered copies of a verified GPU parent to a different CPU group."""

import asyncio
import hmac
import json
import os
import re
import secrets
import time
import uuid

from aiohttp import ClientError, ClientTimeout
from psycopg.types.json import Jsonb
import psycopg

from . import cache, metering, placement
from .store import InferenceError

MIB = 1 << 20
STAMP = re.compile(r"[0-9]+-[0-9]+-[0-9]+-[0-9]+")
HEX = re.compile(r"[a-f0-9]{64}")
LOOKUP = """
 SELECT m.*,r.thread,r.turn,r.source_slot,r.source_version,r.receiver,r.profile,r.tokens,
        r.proof,r.version,r.retired,r.delta
 FROM checkpoint_move m JOIN checkpoint_route r ON r.job=m.job
 """


def configure(api):
    api.transfer_profiles = {}
    api.transfer_owners = set(os.getenv("WEBOS_INFERENCE_TRANSFER_OWNERS", "").split())
    api.active_copies = set()
    api.planning = set()
    for name, group in api.worker_groups.items():
        if "transfer_profile" in group:
            if "cpu_ports" not in group or group["transfer_profile"] not in ("cuda", "p4"):
                raise ValueError("Invalid checkpoint transfer profile")
            api.transfer_profiles[name] = group["transfer_profile"]


def conflict(message="The selected save or transfer changed. Request a new quote."):
    return InferenceError(409, "checkpoint_transfer", message)


def unavailable():
    return InferenceError(503, "transfer_unavailable", "The checkpoint reader is busy or unavailable.")


def group(api, name):
    if not isinstance(name, str) or name not in api.transfer_profiles:
        raise conflict("Choose a CPU group with a compatible checkpoint reader.")
    api.require_enabled(name)
    return api.worker_groups[name]["deployments"][0]


def headers(api, slot, action, plan, expected=""):
    secret = api.meter.slots[slot][1]
    raw = json.dumps([int(time.time()), secrets.token_hex(32), action, plan, expected],
                     sort_keys=True, separators=(",", ":"))
    token = metering.sign(secret, "cpu-http-v1", slot)
    return {"Authorization": "Bearer " + token, "PCC-Transfer": raw,
            "PCC-Signature": metering.sign(secret, "pcc-transfer-v1", raw),
            "Content-Length": str(plan["bytes"] if action == "receive" else 0)}


def url(api, slot):
    return f"http://127.0.0.1:{api.cpu_ports[slot]}/internal/pcc-transfer"


def checked(slot, reply):
    if reply.headers.get("x-pcc-slot") != slot or reply.status != 200:
        if reply.status == 409:
            raise conflict("Checkpoint changed, incompatible or exceeds the receiving pool's space limit.")
        raise unavailable()


async def control(api, slot, action, plan, expected="", body=None):
    signed = headers(api, slot, action, plan, expected)
    timeout = {"describe": 150, "receive": 720, "pin":150, "unpin":150}.get(action, 4)
    try:
        endpoint = url(api,slot)
        if action in ("pin","unpin"):
            endpoint = endpoint.replace("/pcc-transfer","/pcc-pin")
        async with api.client.post(endpoint, headers=signed, data=body,
                                   timeout=ClientTimeout(total=timeout, connect=4, sock_read=180),
                                   allow_redirects=False) as reply:
            checked(slot, reply)
            data = await reply.json()
            result = data["result"]
            proof = metering.sign(api.meter.slots[slot][1], "pcc-transfer-reply-v1",
                                  [signed["PCC-Transfer"], result])
            if not isinstance(result, dict) or not hmac.compare_digest(proof, data["signature"]):
                raise unavailable()
            return result
    except (ClientError, TimeoutError, TypeError, KeyError, ValueError, OSError):
        raise unavailable() from None


def installed(row):
    return row["delta"]["full"] if row.get("delta") else row["payload_bytes"]


def receipt_plan(api, row):
    return dict(job=str(row["job"]), bytes=row["payload_bytes"], tokens=row["tokens"],
                sha=bytes(row["checkpoint_sha"]).hex(), profile=row["profile"],
                scope=api.meter.cache_scope(row["owner"], row["thread"], identity(row)),
                **({"delta": row["delta"]} if row.get("delta") else {}))


def identity(row):
    return "import/" + str(row["job"])


def entries(store, owner, thread):
    with store.transaction() as db:
        return db.execute(LOOKUP + """
            WHERE m.owner=%s AND r.thread=%s AND NOT r.retired
              AND m.status IN ('posted','held') ORDER BY m.started_at DESC
        """, (owner, thread)).fetchall()


def lookup(store, key, thread, job):
    with store.transaction() as db:
        return db.execute(LOOKUP + """
            WHERE m.owner=%s AND m.key_id=%s AND r.thread=%s AND m.job=%s
        """, (key["owner"], key["id"], thread, job)).fetchone()


def retire(store, row):
    with store.transaction() as db:
        db.execute("UPDATE checkpoint_route SET retired=true WHERE job=%s AND version=%s",
                   (row["job"], row["version"]))


async def present(api, row, *, remove=False):
    if row["status"] != "posted" or not row["version"]:
        raise conflict("This transfer has not settled.")
    slot = group(api, row["target_host"])
    if slot != row["receiver"]:
        raise unavailable()
    response = await control(api, slot, "clear" if remove else "status",
                             receipt_plan(api, row), row["version"])
    if response.get("present") is False:
        await asyncio.to_thread(retire, api.store, row)
    elif response.get("present") is not True or remove:
        raise unavailable()
    return response


async def available(api, owner, thread, turn, target):
    if target not in getattr(api, "transfer_profiles", {}):
        return None
    for row in await asyncio.to_thread(entries, api.store, owner, thread):
        if not row.get("delta") and row["target_host"] == target and str(row["turn"]) == str(turn):
            if (await present(api, row))["present"]:
                return row
    return None


def public(row):
    return dict(thread=str(row["thread"]), turn=str(row["turn"]), job=str(row["job"]),
                source=row["source_host"], target=row["target_host"], tokens=row["tokens"],
                **(dict(prefix=row["delta"]["prefix"], full_bytes=installed(row),
                        preparation=row["delta"]["prep"]) if row.get("delta") else {}),
                payload_bytes=row["payload_bytes"], transfer_cc=row["cc"], status=row["status"],
                charged_cc=row["cc"] if row["status"] == "posted" else 0)


def signed_quote(api, key, plan, expires):
    return metering.sign(api.meter.dispatch_key, "pcc-transfer-quote-v1",
                         [str(key["id"]), key["owner"], expires, plan])


async def describe(api, key, thread, target, job):
    from .continuations import latest
    receiver = group(api, target)
    owner = key["owner"]
    root = await asyncio.to_thread(latest, api.store, owner, thread, api.meter.tariff)
    if not root or not root["turn_id"] or not root["worker_group"].endswith("-gpu"):
        raise conflict("Choose a completed GPU turn with an automatic text checkpoint.")
    source = root["worker_group"]
    origin = source[:-3] + "cpu"
    if target == origin:
        raise conflict("The CPU on this machine already uses the GPU's disk. No transfer needed.")
    sender = group(api, origin)
    api.require_enabled(source)
    turn, slot = root["turn_id"], root["slot"]
    if slot not in api.cache_ports or slot not in api.worker_groups[source]["deployments"]:
        raise conflict()
    existing = await available(api, owner, thread, turn, target)
    if existing:
        return dict(public(existing), status="ready", transfer_cc=0, charged_cc=0), None
    current = await cache.contact(api, owner, thread, slot)
    item = current and current.get("automatic")
    if not item or not 4 <= item["tokens"] <= 321024 or not 0 < item["bytes"] <= 6144*MIB:
        raise conflict("No eligible automatic checkpoint on the source.")
    descriptor = dict(scope=api.meter.cache_scope(owner, thread, slot),
                      profile=api.transfer_profiles[origin], bytes=item["bytes"],
                      tokens=item["tokens"], version=item["version"])
    size = item["bytes"]
    if (await control(api, receiver, "capacity", descriptor)).get("fits") is not True:
        raise conflict()
    summary = await control(api, sender, "describe", descriptor)
    if not HEX.fullmatch(str(summary.get("sha"))):
        raise unavailable()
    offer = dict(thread=str(thread), turn=turn, job=str(job), source=source, target=target,
                 tokens=item["tokens"], payload_bytes=size, transfer_cc=(size + MIB - 1) // MIB)
    plan = dict(offer, sender=sender, receiver=receiver, descriptor=descriptor,
                source_slot=slot, sha=summary["sha"])
    return offer, plan


def reserve(store, key, p, proof):
    with store.transaction() as db:
        store.lock_account(db, key["owner"])
        previous = db.execute(LOOKUP + "WHERE m.job=%s", (p["job"],)).fetchone()
        if previous:
            if (previous["key_id"] != key["id"] or previous["owner"] != key["owner"]
                    or previous["proof"] != proof):
                raise conflict()
            return previous, False
        if db.execute("""
            SELECT 1 FROM checkpoint_move m JOIN checkpoint_route r USING(job)
            WHERE m.owner=%s AND (m.status='held' OR (
               m.status='posted' AND NOT r.retired AND r.delta IS NULL AND %s AND r.thread=%s AND r.turn=%s AND m.target_host=%s))
            LIMIT 1
        """, (key["owner"], "delta" not in p, p["thread"], p["turn"], p["target"])).fetchone():
            raise conflict("A transfer is pending or this copy already exists. Check /cache.")
        last = db.execute("""
             SELECT codex_turn::text AS turn,worker_deployment,status
             FROM request WHERE owner=%s AND codex_thread=%s
               AND status IN ('running','generated','completed')
             ORDER BY started_at DESC,id DESC LIMIT 1 FOR SHARE
        """, (key["owner"],p["thread"])).fetchone()
        if (not last or last["turn"] != p["turn"] or last["status"] != "completed"
                or last["worker_deployment"] != p["source_slot"]):
            raise conflict()
        try:
            state = db.execute("SELECT hold_move(%s,%s,%s,%s,%s,%s,%s,%s) AS state",
                               (p["job"], key["id"], key["owner"], p["source"], p["target"],
                                bytes.fromhex(p["sha"]), p["payload_bytes"], p["transfer_cc"])).fetchone()
        except psycopg.Error as error:
            if error.sqlstate == "P4803":
                raise InferenceError(402,"insufficient_cc","Insufficient CC for this transfer.") from None
            raise
        if state["state"] != "start":
            raise conflict()
        db.execute("""INSERT INTO checkpoint_route
            (job,thread,turn,source_slot,source_version,receiver,profile,tokens,proof,delta)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (p["job"], p["thread"], p["turn"], p["source_slot"], p["descriptor"]["version"],
             p["receiver"], p["descriptor"]["profile"], p["tokens"], proof, Jsonb(p["delta"]) if "delta" in p else None))
        return db.execute(LOOKUP + "WHERE m.job=%s", (p["job"],)).fetchone(), True


def settle(store, row, receipt):
    accepted, version = receipt.get("accepted"), receipt.get("version")
    if (type(accepted) is not bool or (not accepted and version is not None)
            or (accepted and (not STAMP.fullmatch(str(version))
                              or int(version.split("-")[-1]) != installed(row)))):
        raise unavailable()
    with store.transaction() as db:
        db.execute("SELECT finish_move(%s,%s,%s,%s,%s,%s)",
                   (row["job"], row["owner"], row["target_host"],
                    row["checkpoint_sha"] if accepted else None,
                    row["payload_bytes"] if accepted else None, accepted))
        if accepted:
            db.execute("UPDATE checkpoint_route SET version=%s WHERE job=%s AND version IS NULL",
                       (version, row["job"]))
        return db.execute(LOOKUP + "WHERE m.job=%s", (row["job"],)).fetchone()


async def resolve(api, row):
    # A signed negative result fences this exact job at the receiver. A
    # missing or busy receiver cannot prove failure and leaves the hold open.
    proof = await control(api, row["receiver"], "resolve", receipt_plan(api, row))
    return await asyncio.to_thread(settle, api.store, row, proof)


def held(store):
    with store.transaction() as db:
        return db.execute(LOOKUP + """WHERE m.status='held'
           AND m.started_at < now()-interval '30 seconds' ORDER BY m.started_at LIMIT 32""").fetchall()


async def recover(api):
    if not api.transfer_profiles:
        return
    for row in await asyncio.to_thread(held, api.store):
        if (row["job"] not in api.active_copies and row["receiver"] in api.cpu_ports
                and not api.worker_groups.get(row["target_host"], {}).get("maintenance")):
            try:
                await resolve(api, row)
            except InferenceError:
                continue


async def execute(api, key, p, proof):
    job = uuid.UUID(p["job"])
    if job in api.active_copies:
        raise conflict("Transfer already running. Check its receipt.")
    api.active_copies.add(job)
    try:
        row, start = await asyncio.to_thread(reserve, api.store, key, p, proof)
        if not start:
            return public(row)
        try:
            if "delta" in p:
                from .prefix import export
                slot = p["source_slot"]
                endpoint, auth = export(api, p)
            else:
                slot = p["sender"]
                endpoint, auth = url(api, slot), headers(api, slot, "export", p["descriptor"])
            async with api.client.post(endpoint, headers=auth,
                                       timeout=ClientTimeout(total=700, connect=5, sock_read=60),
                                       auto_decompress=False, allow_redirects=False) as stream:
                checked(slot, stream)
                if stream.content_length != row["payload_bytes"] or stream.headers.get("Content-Encoding"):
                    raise conflict()
                receipt = await control(api, row["receiver"], "receive", receipt_plan(api, row),
                                        body=stream.content)
            return public(await asyncio.to_thread(settle, api.store, row, receipt))
        except (InferenceError, ClientError, OSError, TimeoutError, ValueError):
            try:
                return public(await resolve(api, row))
            except InferenceError:
                return public(row)
    finally:
        api.active_copies.discard(job)


async def command(api, key, thread, data):
    action = data["action"]
    base = {"action","thread"}
    fields = {"quote-copy": {"target"}, "copy-status": {"job"},
              "copy": {"target","job","quote","expires","max_cc"}}[action]
    if api.transfer_owners and key["owner"] not in api.transfer_owners:
        raise InferenceError(403, "transfer_disabled", "Checkpoint copies are not enabled for this account.")
    if set(data) != base | fields or not api.transfer_profiles:
        raise conflict("Transfer is not configured or parameters are incomplete.")
    job = uuid.uuid4() if action == "quote-copy" else placement.uuid_value(data["job"])
    if not job:
        raise conflict()
    if action != "quote-copy":
        row = await asyncio.to_thread(lookup, api.store, key, thread, job)
        if row:
            if action == "copy" and (row["proof"] != data["quote"] or row["target_host"] != data["target"]):
                raise conflict()
            if action == "copy-status" and row.get("delta") and row["status"] == "posted":
                # A settled receipt remains available even if the cache is offline.
                result = public(row)
                result["present"] = False
                if not row["retired"]:
                    try:
                        result["present"] = (await present(api, row))["present"]
                    except InferenceError:
                        result["present"] = None
                return result
            return public(row)
        if action == "copy-status":
            raise InferenceError(404,"transfer_missing","No such transfer for this thread and API key.")
    if action == "copy" and (not HEX.fullmatch(str(data["quote"])) or type(data["expires"]) is not int
            or not time.time() <= data["expires"] <= time.time()+300
            or type(data["max_cc"]) is not int or not 1 <= data["max_cc"] <= 6144):
        raise conflict()
    if key["owner"] in api.planning:
        raise conflict("A transfer quote is already in progress.")
    api.planning.add(key["owner"])
    try:
        offer, plan = await describe(api, key, thread, data["target"], job)
    finally:
        api.planning.discard(key["owner"])
    if plan is None:
        if action == "copy":
            raise conflict("This destination already has a copy. Check /cache.")
        return offer
    if action == "quote-copy":
        expires = int(time.time()) + 300
        return dict(offer, status="quoted", expires=expires, charged_cc=0,
                    quote=signed_quote(api, key, plan, expires))
    proof = signed_quote(api, key, plan, data["expires"])
    if (data["expires"] < time.time() or not hmac.compare_digest(proof, data["quote"])
            or offer["transfer_cc"] > data["max_cc"]):
        raise conflict()
    # After explicit authorization, finish settling even if the terminal closes.
    task = asyncio.create_task(execute(api, key, plan, proof))
    api.pending.add(task)
    task.add_done_callback(api.pending.discard)
    return await asyncio.shield(task)


def prices(store, tariff, target):
    with store.transaction() as db:
        return db.execute("""
            SELECT worker_group AS cpu,ram,disk,fresh,accepted,input_premium,output_premium
            FROM token_rate WHERE tariff=%s AND worker_group=%s
        """, (tariff, target)).fetchone()


async def remote(api, owner, thread, target, latest):
    if not latest or latest["cpu"] == target:
        return None
    row = await available(api, owner, thread, latest["turn_id"], target)
    if not row:
        raise conflict("No verified copy for this turn on the chosen CPU. Request a copy first.")
    return row


async def inventory(api, owner, thread, copies, missing, targets):
    locations, pending = {}, False
    if not getattr(api, "transfer_profiles", None):
        return locations, pending
    rows = await asyncio.to_thread(entries, api.store, owner, thread)
    for row in rows:
        if row["status"] == "held":
            pending = True
            continue
        try:
            if (await present(api, row))["present"]:
                slot = identity(row)
                targets[slot] = row["version"]
                locations[slot] = row
                copies.append(dict(worker=row["target_host"], kind="automatic", transferred=True,
                                   turn=str(row["turn"]), bytes=installed(row),
                                   tokens=row["tokens"], cold_input_cc=None))
        except InferenceError:
            missing.append(row["target_host"])
    return locations, pending
