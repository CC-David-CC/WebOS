"""Optional, exact GPU instruction prefixes on a previously paid remote parent."""

import asyncio
import json
import os
import time
import uuid

from aiohttp import ClientTimeout

from . import cache, metering, transfers as moves


def permitted(api, key, gpu, cpu):
    route = f"{gpu}/{cpu}"
    if (
        route not in os.getenv("WEBOS_INFERENCE_GPU_PREFIX", "").split(",")
        or api.transfer_owners
        and key["owner"] not in api.transfer_owners
    ):
        raise moves.conflict(
            "GPU preparation is unavailable on this route. Preview without it."
        )
    api.require_enabled(gpu)
    moves.group(api, cpu)


async def snapshot(api, key, parent, anchor, gpu, cpu):
    permitted(api, key, gpu, cpu)
    base = await moves.available(api, key["owner"], parent, anchor, cpu)
    if not base or base["source_host"] != gpu or base["key_id"] != key["id"]:
        raise moves.conflict("Copy this exact GPU turn to the selected CPU first.")
    slot = base["source_slot"]
    current = await cache.contact(api, key["owner"], parent, slot)
    item = (current or {}).get("automatic", {})
    if (
        not item.get("version") or item.get("bytes") != base["payload_bytes"]
        or item.get("tokens") != base["tokens"]
    ):
        raise moves.conflict()
    # The receiver must have room for the reconstructed slot and a protected
    # private generation. Keep this exact base during the read-only capacity check.
    # The v1 qtree producer limits changed regions to 512 MiB.
    upper = base["payload_bytes"] + 512 * moves.MIB
    if upper > 6144 * moves.MIB:
        raise moves.conflict("This parent is too large for GPU preparation.")
    capacity = dict(moves.receipt_plan(api, base), bytes=upper, delta={"full":upper})
    if (await moves.control(api, base["receiver"], "capacity", capacity)).get("fits") is not True:
        raise moves.conflict("No room for a prepared checkpoint and its active reader.")
    return dict(
        slot=slot,
        version=item["version"],
        quote=dict(saved_tokens=item["tokens"], turn=str(anchor), model=gpu),
        gpu=dict(
            base_job=str(base["job"]),
            destination=cpu,
            slot=slot,
            base_sha=bytes(base["checkpoint_sha"]).hex(),
        ),
    )


def endpoint(api, slot):
    return f"http://127.0.0.1:{api.cache_ports[slot]}/internal/pcc-prefix"


async def dispatch(api, payload):
    slot = payload["pcc_branch"]["gpu"]["slot"]
    reply = await api.client.post(
        endpoint(api, slot),
        json=payload,
        allow_redirects=False,
        timeout=ClientTimeout(total=300, connect=5),
    )
    if reply.status == 200 and reply.headers.get("x-litellm-model-id") != slot:
        reply.close()
        raise moves.unavailable()
    return reply


def export(api, plan):
    slot = plan["source_slot"]
    raw = json.dumps(
        [int(time.time()), plan["export"], plan["sha"]], separators=(",", ":")
    )
    return endpoint(api, slot) + "/export", {
        "PCC-Export": raw,
        "PCC-Signature": metering.sign(api.meter.slots[slot][1], "side-export-v1", raw),
    }


def proof(store, key, parent, prep):
    with store.transaction() as db:
        return db.execute(
            """
            SELECT j.anchor,j.target,j.request_id,o.worker_slot,o.receipt->'side_proof' AS side,
                   m.resident+m.host_ram+m.local_disk AS reused,m.evaluated,m.accepted
            FROM fleet_job j JOIN request r ON r.id=j.request_id
            JOIN meter_order o ON o.request_id=r.id JOIN meter m ON m.request_id=r.id
            WHERE j.key_id=%s AND j.owner=%s AND j.parent=%s AND j.job=%s AND j.kind='gpu'
              AND r.status='completed' AND o.worker_group=j.target AND o.settled_at IS NOT NULL
              AND o.receipt_signature IS NOT NULL AND o.receipt->>'outcome'='stop'
        """,
            (key["id"], key["owner"], parent, prep),
        ).fetchone()


def validate(row, base):
    s = row["side"]
    if (
        not s
        or s.get("mode") != "prepare"
        or not base
        or base["status"] != "posted"
        or base["retired"]
        or base["delta"]
        or str(base["job"]) != s["base_job"]
        or base["source_host"] != row["target"]
        or base["target_host"] != s["destination"]
        or base["source_slot"] != row["worker_slot"]
        or base["turn"] != row["anchor"]
        or row["accepted"]
        or s["question"] != 0
        or not row["reused"] == s["base"] == base["tokens"]
        or not 0 < row["evaluated"] == s["shared"] <= 1151
        or not 0 < s["size"] < s["full"] <= 6144 * moves.MIB
        or not all(moves.HEX.fullmatch(s[k]) for k in ("sha", "prefix"))
    ):
        raise moves.conflict("Missing or inconsistent GPU preparation receipt.")


async def deliver(api, key, parent, prep, job, limit):
    if (
        not prep
        or job != uuid.uuid5(prep, "pcc-side-v1")
        or type(limit) is not int
        or not 1 <= limit <= 6144
    ):
        raise moves.conflict()
    old = await asyncio.to_thread(moves.lookup, api.store, key, parent, job)
    if old:
        if not old["delta"] or old["delta"]["prep"] != str(prep) or old["cc"] > limit:
            raise moves.conflict()
        return moves.public(old)
    row = await asyncio.to_thread(proof, api.store, key, parent, prep)
    if not row or not row["side"]:
        raise moves.conflict()
    s = row["side"]
    base = await asyncio.to_thread(moves.lookup, api.store, key, parent, s["base_job"])
    validate(row, base)
    permitted(api, key, row["target"], s["destination"])
    charge = (s["size"] + moves.MIB - 1) // moves.MIB
    if charge > limit or not (await moves.present(api, base))["present"]:
        raise moves.conflict()
    delta = dict(
        prep=str(prep),
        prefix=s["prefix"],
        full=s["full"],
        base=s["base"],
        base_version=base["version"],
        base_sha=bytes(base["checkpoint_sha"]).hex(),
        base_scope=api.meter.cache_scope(key["owner"], parent, moves.identity(base)),
    )
    descriptor = dict(profile=base["profile"], version=base["source_version"])
    plan = dict(
        job=str(job),
        thread=str(parent),
        turn=str(row["anchor"]),
        sha=s["sha"],
        source=row["target"],
        source_slot=row["worker_slot"],
        target=s["destination"],
        receiver=base["receiver"],
        export=str(row["request_id"]),
        tokens=s["base"] + s["shared"],
        transfer_cc=charge,
        payload_bytes=s["size"],
        descriptor=descriptor,
        delta=delta,
    )
    # One transfer identity per GPU order. A lost acknowledgement can only recover this move.
    return await moves.execute(api, key, plan, moves.signed_quote(api, key, plan, 0))


async def use(api, key, parent, anchor, cpu, job, base):
    row = await asyncio.to_thread(moves.lookup, api.store, key, parent, job)
    if (
        not row
        or not row["delta"]
        or row["retired"]
        or row["turn"] != anchor
        or row["target_host"] != cpu
        or row["delta"]["base_version"] != base["version"]
        or row["delta"]["base_sha"] != bytes(base["checkpoint_sha"]).hex()
        or row["delta"]["base_scope"]
        != api.meter.cache_scope(key["owner"], parent, moves.identity(base))
    ):
        raise moves.conflict()
    permitted(api, key, row["source_host"], cpu)
    if not (await moves.present(api, row))["present"]:
        raise moves.conflict("The prepared prefix expired. Preview again.")
    return row, dict(
        prefix=row["delta"]["prefix"],
        move=str(job),
        shared=row["tokens"] - base["tokens"],
    )
