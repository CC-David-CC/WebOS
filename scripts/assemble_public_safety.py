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


def source_dir(sources, app):
    standard = sources / app
    if app == "vehicle-registry" and not standard.is_dir():
        return sources / "Vehicle-Registry"
    if app == "custody-management" and not standard.is_dir():
        return sources / "Custody-Management"
    return standard


NATIVE = {"legal-case-management":"custody-orders.mjs","fleet":"person-transport.mjs"}


def retain_menu(previous, deployed, proposed):
    """Keep the five existing Public Safety launchers across Desktop-only builds."""
    def render(source):
        insertions = [
            (b"const threeDApps=Object.freeze({",
             b"const policeApps={'custody-management':'Custody Management','vehicle-registry':'Vehicle Registry',"
             b"'public-safety-portal':'Public Safety Portal','police-dispatch':'Police Dispatch',"
             b"'police-records':'Police Records'};\n"),
            (b"  ...(Object.keys(threeDApps).some(id=>enabledApp(id)) ? [{",
             b"  {name:'Public Safety',icon:'help',children:Object.values(policeApps).map(name=>({name,icon:'help'}))},\n"),
            (b"const applicationIds=Object.freeze({",
             b"...Object.fromEntries(Object.entries(policeApps).map(([id,name])=>[name,id])),"),
            (b"const applicationDisplayNames=Object.freeze({",
             b"...Object.fromEntries(Object.entries(policeApps).map(([id,name])=>[id,[name,name]])),"),
        ]
        for anchor, addition in insertions:
            if source.count(anchor) != 1 or addition in source:
                raise ValueError("Unexpected Desktop launcher input")
            source = source.replace(anchor, addition+anchor if addition.endswith(b"\n") else anchor+addition)
        return source

    if render(previous) != deployed:
        raise ValueError("Existing deployed Desktop differs from the reviewed launcher overlay")
    return render(proposed)


def native_source(sources, name):
    candidate = sources / name
    if (candidate / "webos/app.json").is_file():
        return candidate
    return Path(__file__).resolve().parents[1] / "apps" / name


def extend_native(base, dest, entry, source):
    name = entry["id"]
    old = (base / entry["path"]).parent
    changes = {n:(source / "webos" / n).read_bytes() for n in ("index.mjs",NATIVE[name])}
    changes["agency-desk.mjs"] = (Path(__file__).resolve().parents[1] / "assembly/viewer/agency-desk.mjs").read_bytes()
    inventory = dict(entry["files"])
    for path, data in changes.items():
        inventory[path] = {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
    bundle = hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest()
    folder = Path("assets/desktop/apps") / name / bundle
    for path, meta in inventory.items():
        target = dest / folder / path
        target.parent.mkdir(exist_ok=True,parents=True)
        if path in changes:
            if not target.exists():
                target.write_bytes(changes[path])
        elif not target.exists():
            os.link(old / path,target)
        with target.open("rb") as handle:
            if target.stat().st_size!=meta["bytes"] or hashlib.file_digest(handle,"sha256").hexdigest()!=meta["sha256"]:
                raise ValueError(f"Native package content mismatch in {name}/{path}")
    return {**entry,"files":inventory,"bundleSHA256":bundle,"path":str(folder/"index.mjs"),**inventory["index.mjs"]}


def assemble(base, dest, sources, custody=False):
    shutil.copytree(base, dest, copy_function=os.link)
    registry = dest / "assets/desktop/apps.json"
    profile = dest / "viewer-profile.json"
    apps = json.loads(registry.read_bytes())
    settings = json.loads(profile.read_bytes())
    apps_to_install = ["police-dispatch", "police-records", "public-safety-portal", "vehicle-registry"]
    if custody:
        apps_to_install.append("custody-management")
        apps["apps"] = [extend_native(base,dest,a,native_source(sources,a["id"])) if a["id"] in NATIVE else a for a in apps["apps"]]
    for name in apps_to_install:
        source = source_dir(sources, name)
        files = {p.name: p.read_bytes() for p in source.glob("*.mjs")}
        if name in ("police-records", "police-dispatch", "custody-management"):
            files["incident-overview.mjs"] = (Path(__file__).resolve().parents[1] / "integration/public-safety/incident-overview.mjs").read_bytes()
        if name in ("police-records", "police-dispatch"):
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
    launcher = data.split(anchor, 1)[1].split(b"};", 1)[0]
    launchers = [(b"vehicle-registry", b"Vehicle Registry"), (b"public-safety-portal", b"Public Safety Portal")]
    if custody:
        launchers.append((b"custody-management", b"Custody Management"))
    for key, label in launchers:
        if b"'" + key + b"':" not in launcher:
            data = data.replace(anchor, anchor + b"'" + key + b"':'" + label + b"',")
    replace(js, data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base","dest","sources"):
        p.add_argument(name,type=Path)
    p.add_argument("--custody",action="store_true",help="Include the custody qualification app")
    args = p.parse_args()
    assemble(args.base,args.dest,args.sources,args.custody)
