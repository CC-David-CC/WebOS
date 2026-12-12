"""Expose group capabilities from the operator manifest, without disclosing deployments."""


import os


def prices(store, tariff):
    with store.transaction() as db:
        rows = db.execute(
            """
            SELECT worker_group,ram,disk,fresh,accepted,input_premium,output_premium
            FROM token_rate WHERE tariff=%s
        """,
            (tariff,),
        ).fetchall()
    return {
        r["worker_group"]: dict(
            resident=r["input_premium"],
            ram=r["ram"] + r["input_premium"],
            disk=r["disk"] + r["input_premium"],
            input=r["fresh"] + r["input_premium"],
            output=r["accepted"] + r["output_premium"],
        )
        for r in rows
    }


def describe(api, key, name, group, rates):
    host, processor = name.removeprefix("qwen4-").rsplit("-", 1)
    paused = group.get("maintenance", False)
    cpu = processor == "cpu"
    peer = f"qwen4-{host}-cpu"
    allowed = not api.transfer_owners or key["owner"] in api.transfer_owners
    info = dict(
        kind="worker_group",
        schema=1,
        host=host,
        processor=processor,
        hardware=group.get("hardware", processor.upper()),
        vision=not cpu and group.get("vision", False),
        slots=0 if paused else len(group["deployments"]),
        maintenance=paused,
        context_tokens=321024 if cpu else group.get("context_tokens", 400000),
        max_output_tokens=128 if cpu else group.get("max_output_tokens", 32768),
        checkpoint=any(slot in api.cache_ports for slot in group["deployments"]),
        transfer=allowed
        and not paused
        and peer in api.transfer_profiles
        and not api.worker_groups[peer].get("maintenance"),
        jobs=getattr(api, "fleet_enabled", False),
        cc_per_1000=rates.get(name),
    )
    if cpu:
        info.update(continuation_only=True, source=name[:-3] + "gpu", decoding="greedy", thinking=False)
        if info["transfer"] and info["jobs"]:
            routes = os.getenv("WEBOS_INFERENCE_GPU_PREFIX", "").split(",")
            info["prefix_sources"] = sorted(
                src for src, cfg in api.worker_groups.items()
                if src.endswith("-gpu") and not cfg.get("maintenance") and f"{src}/{name}" in routes
            )
    return dict(id=name, object="model", created=0, owned_by="webos", webos=info)
