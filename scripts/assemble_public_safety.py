"""Assemble all three safety apps over the installed police training desktop."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil


def replace(path, data):
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    temp.replace(path)


def assemble(base, dest, sources):
    shutil.copytree(base, dest, copy_function=os.link)
    registry = dest / "assets/desktop/apps.json"
    profile = dest / "viewer-profile.json"
    apps = json.loads(registry.read_bytes())
    settings = json.loads(profile.read_bytes())
    for name in ("police-dispatch", "police-records", "public-safety-portal"):
        source = sources / name
        files = {p.name: p.read_bytes() for p in source.glob("*.mjs")}
        if name != "public-safety-portal":
            for asset in ("workspace.mjs","style.css"):
                files[asset] = (sources / "police-dispatch" / asset).read_bytes()
        for css in source.glob("*.css"):
            files[css.name] = css.read_bytes()
        inventory = {k: {"bytes":len(v),"sha256":hashlib.sha256(v).hexdigest()} for k,v in files.items()}
        bundle = hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest()
        folder = Path("assets/desktop/apps") / name / bundle
        (dest / folder).mkdir(parents=True, exist_ok=True)
        for asset, data in files.items():
            target = dest / folder / asset
            if target.exists():
                if target.read_bytes() != data:
                    raise ValueError(f"Bundle content mismatch: {target}")
            else:
                target.write_bytes(data)
        entry = dict(id=name,kind="browser",path=str(folder / "index.mjs"),**inventory["index.mjs"],
                     bundleSHA256=bundle,files=inventory,styles=[k for k in files if k.endswith(".css")])
        apps["apps"] = [a for a in apps["apps"] if a["id"] != name] + [entry]
        if name not in settings["apps"]:
            settings["apps"].append(name)
    replace(registry,json.dumps(apps).encode())
    replace(profile,json.dumps(settings).encode())
    js = dest / "app.js"
    anchor = b"const policeApps={"
    data = js.read_bytes()
    if data.count(anchor) != 1:
        raise ValueError("Expected the police training desktop launcher.")
    replace(js,data.replace(anchor,anchor + b"'public-safety-portal':'Public Safety Portal',"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base","dest","sources"):
        p.add_argument(name,type=Path)
    args = p.parse_args()
    assemble(args.base,args.dest,args.sources)
