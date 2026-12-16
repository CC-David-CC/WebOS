"""Account and thread scoped disk cache control. Never accepts file or worker names."""
import asyncio
import hmac
import re
import secrets
import time

from aiohttp import ClientError, ClientTimeout

from .metering import sign
from .store import InferenceError


def inventory(store, owner, thread, tariff):
    with store.transaction() as db:
        rows = db.execute("""
            SELECT DISTINCT o.worker_slot, o.worker_group, t.fresh + t.input_premium AS rate
            FROM request r JOIN meter_order o ON r.id=o.request_id
            JOIN token_rate t ON t.tariff=%s AND t.worker_group=o.worker_group
            WHERE r.owner=%s AND r.codex_thread=%s AND o.worker_slot IS NOT NULL
            ORDER BY o.worker_slot
            """, (tariff, owner, thread)).fetchall()
        busy = db.execute("""
            SELECT 1 FROM request r JOIN meter_order o ON r.id=o.request_id
            WHERE r.owner=%s AND r.codex_thread=%s AND o.settled_at IS NULL LIMIT 1
            """, (owner, thread)).fetchone()
    return rows, bool(busy)


async def contact(api, owner, thread, slot, expected=""):
    _, secret = api.meter.slots[slot]
    scope = api.meter.cache_scope(owner, thread, slot)
    raw = f"{int(time.time())}/{secrets.token_hex(16)}/{scope}/{expected}"
    headers = {"PCC-Cache": raw, "PCC-Signature": sign(secret, "cache-v1", raw)}
    url = f"http://127.0.0.1:{api.cache_ports[slot]}/internal/pcc-cache"
    try:
        async with api.client.post(url, headers=headers, allow_redirects=False,
                                   timeout=ClientTimeout(total=4)) as response:
            if response.status != 200:
                return None
            data = await response.json()
            result = data["result"]
            if hmac.compare_digest(sign(secret, "cache-reply-v1", [raw, result]), data["signature"]):
                return result
    except (ClientError, TimeoutError, ValueError, KeyError, TypeError):
        pass
    return None


def confirmation(key, owner, thread, copies, minute):
    return sign(key, "clear-temporary-v1", [owner, str(thread), copies, minute])[:12]


async def manage(api, owner, thread, action, confirm):
    if action not in ("status", "preview", "clear") or (
        not re.fullmatch("[a-f0-9]{12}", confirm) if action == "clear" else confirm != ""
    ):
        raise InferenceError(400, "invalid_cache_command", "Choose a valid cache operation.")
    rows, busy = await asyncio.to_thread(inventory, api.store, owner, thread, api.meter.tariff)
    managed = {r["worker_slot"]: r for r in rows if r["worker_slot"] in api.cache_ports}
    unsupported = sorted({r["worker_group"] for r in rows if r["worker_slot"] not in managed})
    results = await asyncio.gather(*(contact(api, owner, thread, slot) for slot in managed))
    copies, missing, targets = [], [], {}
    for (slot, row), result in zip(managed.items(), results):
        if result is None:
            missing.append(row["worker_group"])
            continue
        for kind in ("named", "automatic"):
            if kind not in result:
                continue
            entry = result[kind]
            size, tokens = entry["bytes"], entry["tokens"]
            copies.append(dict(worker=row["worker_group"], kind=kind, bytes=size, tokens=tokens,
                               cold_input_cc=(tokens * row["rate"] + 999) // 1000 if tokens else None))
            if kind == "automatic":
                targets[slot] = entry["version"]
    from . import continuations, transfers
    imported, copying = await transfers.inventory(api, owner, thread, copies, missing, targets)
    busy = busy or copying
    answer = dict(thread=str(thread), action=action, copies=copies, unsupported=unsupported,
                  unavailable=missing, busy=busy, storage_cc_per_day=0, charged_cc=0,
                  checked=[r["worker_group"] for slot, r in managed.items() if r["worker_group"] not in missing])
    if action == "status" and targets and not busy and getattr(api, "cpu_ports", None):
        from .continuations import ram_status
        automatic = {slot:result["automatic"] for slot,result in zip(managed,results) if slot in targets}
        ram = await ram_status(api, owner, thread, automatic)
        if ram is not None:
            answer["cpu_ram"] = ram
    if action == "status" and imported and not busy:
        answer["replica_ram"] = []
        for slot, row in imported.items():
            data = await continuations.reader_status(api, owner, thread, slot, row["target_host"],
                str(row["turn"]), dict(tokens=row["tokens"], version=row["version"]))
            answer["replica_ram"].append(data)
    minute = int(time.time()) // 60

    def code(when):
        return confirmation(api.meter.dispatch_key, owner, thread, targets, when)

    ready = targets and not (busy or missing)
    if action == "preview" and ready:
        answer["confirm"] = code(minute)
    if action == "clear":
        if not ready or not any(hmac.compare_digest(confirm, code(m)) for m in (minute, minute - 1)):
            raise InferenceError(409, "cache_changed", "Run /cache clear again to refresh the preview.")

        sizes = {slot: result["automatic"]["bytes"] for slot, result in zip(managed, results)
                 if slot in targets}
        sizes.update({slot: transfers.installed(row) for slot,row in imported.items()})

        async def remove(slot, version):
            # A reader can finish the unlink after losing the acknowledgement.
            # Verify absence with one read. Never repeat a destructive request.
            result = None
            try:
                if slot in imported:
                    result = await transfers.present(api, imported[slot], remove=True)
                else:
                    result = await contact(api, owner, thread, slot, version)
            except InferenceError:
                pass
            if result and result.get("removed") == sizes[slot]:
                return result
            try:
                if slot in imported:
                    check = await transfers.present(api, imported[slot])
                    absent = check.get("present") is False
                else:
                    check = await contact(api, owner, thread, slot)
                    absent = check is not None and "automatic" not in check
            except InferenceError:
                return None
            return dict(removed=sizes[slot], rechecked=True) if absent else None

        removed = await asyncio.gather(*(remove(slot, version) for slot, version in targets.items()))
        answer["removed_bytes"] = sum(item["removed"] for item in removed if item)
        answer["rechecked"] = sum(1 for item in removed if item and item.get("rechecked"))
        answer["incomplete"] = any(item is None for item in removed)
        answer["copies"] = [c for c in copies if c["kind"] == "named"]
    return answer
