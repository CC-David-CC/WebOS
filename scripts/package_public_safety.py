"""Build a delta from an existing release, using committed app pins and verified desktop files."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin
import subprocess
import tarfile

from component_sources import read_pins
from assemble_public_safety import replace, source_dir, native_source, NATIVE

APPS = ("police-dispatch", "police-records", "public-safety-portal", "vehicle-registry")
SERVER = {
    "police-dispatch": ("service.py","dispatch.py","training.py","provision.py","operations.py",
                       "rehearsal/local_desks.py","rehearsal/desktop_service.py","agency.sql",
                       "dispatch_ops.sql","incident_responsibility.sql","coverage.sql","scheduled_relief.sql","dispatch_coverage.py","coverage_grants.psql","agency_grants.psql","dispatch_ops_grants.psql"),
    "police-records": ("records.py","records_ops.sql","records_ops_grants.psql","followup.sql","followup_grants.psql","vehicle_handoff.sql","vehicle_handoff_grants.psql"),
    "custody-management": ("custody_management.py","migrations/001_custody.sql","migrations/002_transport.sql",
                          "migrations/003_transport_delivery.sql","migrations/004_verified_handoffs.sql","migrations/grants.psql"),
    "vehicle-registry": ("vehicle_registry.py","migrations/001_registry.sql","migrations/002_applicant.sql","migrations/003_case_handoff.sql","migrations/grants.psql"),
    "public-safety-portal": ("portal.py","admin.py","producer_service.py","schema.sql","grants.psql","mapped_place.sql","mapped_place_grants.psql"),
}

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def write_json(path,data):
    replace(path,(json.dumps(data,separators=(",",":"))+"\n").encode())

def package(base, desktop, sources, out, custody=False):
    apps = (*APPS, "custody-management", *NATIVE) if custody else APPS
    parent = Path(__file__).resolve().parents[1]
    git = lambda repo,*args: subprocess.check_output(["git","-C",str(repo),*args],text=True).strip()
    pins = {app:read_pins(parent)["apps/"+app] for app in apps}
    def checkout(app):
        return native_source(sources,app) if app in NATIVE else source_dir(sources,app)
    for app in apps:
        if app in NATIVE:
            pins[app]["url"] = urljoin("https://github.com/CC-David-CC/WebOS.git/",git(parent,"config","-f",".gitmodules","--get","submodule."+app+".url"))
        if git(checkout(app),"rev-parse","HEAD") != pins[app]["commit"] or git(checkout(app),"status","--porcelain","--untracked-files=no"):
            raise ValueError(f"{app} source differs from parent pin")
    out.mkdir(parents=True, exist_ok=False)
    old = digest(base/"viewer-release.json")
    manifest = json.loads((base/"viewer-release.json").read_bytes())
    rows = {row["path"]:row for row in manifest["files"]}
    for path in ("viewer-build.json","assets/desktop/apps.json","app.js","viewer-profile.json"):
        if digest(base/path) != rows[path]["sha256"]:
            raise ValueError(f"Unverified baseline {path}")
    parent_commit = git(parent,"rev-parse","HEAD")
    overlay = dict(previousRelease=old,sources=pins)
    build = json.loads((base/"viewer-build.json").read_bytes())
    for meta in (build,manifest):
        meta["parentCommit"]=parent_commit
        meta["appOverlays"].append(overlay)
        meta["apps"]=list(dict.fromkeys([*meta["apps"],*apps]))
    write_json(desktop/"viewer-build.json",build)
    manifest["components"]["."]=parent_commit
    for app,pin in pins.items():
        key="apps/"+app
        manifest["components"][key]=pin["commit"]
        manifest["lockedSources"][key]=pin
        manifest["sourceObjectFormats"][key]=pin["objectFormat"]
    changed=[]
    for path in sorted(desktop.rglob("*")):
        if not path.is_file() or path.name=="viewer-release.json": continue
        rel=path.relative_to(desktop).as_posix()
        row=dict(path=rel,sha256=digest(path),bytes=path.stat().st_size)
        if rows.get(rel)!=row:
            changed.append(rel)
            rows[rel]=row
    manifest["files"]=[rows[k] for k in sorted(rows)]
    write_json(desktop/"viewer-release.json",manifest)
    with tarfile.open(out/"viewer-delta.tar","w",dereference=True) as t:
        for rel in [*changed,"viewer-release.json"]:t.add(desktop/rel,rel)
    with tarfile.open(out/"backend.tar","w") as t:
        for rel in ("worldos_public_safety.py","upgrade.psql"):
            t.add(parent/"integration/public-safety"/rel,rel)
        if custody:
            t.add(parent/"integration/public-safety/custody-upgrade.psql","custody-upgrade.psql")
        native_files = {
            "legal-case-management": ("webos_legal_backend",("custody_orders.py","migrations/005_custody_orders.psql","migrations/006_custody_order_directory.psql")),
            "fleet": ("webos_fleet_backend",("person_transport.py","migrations/011_person_transport.psql","migrations/012_custody_progress.psql")),
        }
        for app in apps:
            if app in NATIVE:
                package, files = native_files[app]
                for rel in ("__init__.py",*files):
                    t.add(checkout(app)/"server"/rel,package+"/"+rel)
                continue
            for rel in SERVER[app]:
                name="portal-"+rel if app=="public-safety-portal" and rel in ("schema.sql","grants.psql") else rel
                if app=="custody-management" and rel.startswith("migrations/"):
                    name="custody-"+rel
                t.add(source_dir(sources,app)/rel,name)
    write_json(out/"release.json",dict(previous=old,release=digest(desktop/"viewer-release.json"),parent=parent_commit,
               apps=pins,backendSHA256=digest(out/"backend.tar"),deltaSHA256=digest(out/"viewer-delta.tar")))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","desktop","sources","out"):p.add_argument(name,type=Path)
    p.add_argument("--custody",action="store_true")
    package(**vars(p.parse_args()))
