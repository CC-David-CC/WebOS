"""Run the Cardboard release tests against real, isolated WebOS stacks."""

import argparse
import hashlib
import importlib.metadata
import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import build
import adversity
import assembly_labels
import database
import fabrication
import journey
import manual_save
import privacy
import record
import recovery
import studies
import vectorcraft
import workshop
from browser import SIZES, write_result
from playwright.sync_api import sync_playwright
from stack import Stack
from verify_exports import verify_journey

APP = "cardboard-studio"
OWNER = "apps/" + APP
SECTIONS = [
    *SIZES,
    "studies",
    "fabrication",
    "labels",
    "editor",
    "manual",
    "privacy",
    "faults",
    "recovery",
    "missing",
    "retire",
    "demo",
]


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_release(backend, site):
    # The host deploys additive overlays. The old full-build gateway receipt
    # predates the overlays and cannot attest to the running gateway.
    info = read(backend.parent / "build.json")
    assert site.parent.resolve() == backend.parent.resolve()
    gateway = build.files(backend)
    local = build.files(site)
    assert gateway == info["backend"] and local == info["public"]
    assert local["viewer-release.json"] == info["viewer"]
    v = read(site / "viewer-release.json")
    web = {row["path"]: row for row in v["files"]}
    assert len(web) == len(v["files"])
    for name, checksum in local.items():
        if name != "viewer-release.json":
            assert web[name] == dict(path=name, sha256=checksum, bytes=(site / name).stat().st_size)
    overlay = v["appOverlays"][-1]
    assert overlay == read(site / "viewer-build.json")["appOverlays"][-1]
    assert overlay["stage"] == "cardboard-studio" and overlay["previousRelease"] == info["previousViewer"]
    assert (
        info["parent"]
        == overlay["parentCommit"]
        == read(site / "assets/desktop/cache-manifest.json")["release"]
    )
    assert v["components"][OWNER] == overlay["appCommit"]
    assert v["components"]["platform/desktop"] == overlay["desktopCommit"]
    pin = read(backend / "webos_cardboard_backend/print-source.json")
    assert (
        pin["cardboard"] == overlay["appCommit"]
        and pin["vectorcraftPrint"] == overlay["vectorcraftEncoderSource"]
    )
    assert pin["encoderSHA256"] == gateway["webos_cardboard_backend/cardboard-ai"]
    assert APP in read(site / "viewer-profile.json")["apps"]
    assert all(local.get(name) == digest for name, digest in info["delta"].items())
    (entry,) = [e for e in read(site / "assets/desktop/apps.json")["apps"] if e["id"] == APP]
    assert entry["bundleSHA256"] == overlay["bundleSHA256"]
    root = Path(entry["path"]).parent
    assert root.parent == Path("assets/desktop/apps") / APP
    public = {str(root / n) for n in entry["files"]}
    # The current registry names one bundle. Older, immutable bundles stay
    # available to open tabs. Require an unbroken history and valid member hashes.
    history = [o["bundles"][APP] for o in v["appOverlays"] if APP in o.get("bundles", {})]
    previous = None
    retained = set()
    for link in history:
        assert link["previous"] == previous
        previous = link["current"]
        assert previous not in retained
        retained.add(previous)
    assert previous == entry["bundleSHA256"]
    prefix = str(root.parent) + "/"
    assert {n for n in web if n.startswith(str(root) + "/")} == public
    assert {n[len(prefix):].split("/")[0] for n in web if n.startswith(prefix)} == retained
    assert all(name in local for name in web if name.startswith(prefix))
    assert public <= local.keys()
    assert all(web[str(root / n)]["sha256"] == f["sha256"] for n, f in entry["files"].items())
    assert all(Path(n).suffix in ("", ".js", ".mjs", ".html", ".css") for n in public)
    packaged = backend / "webos_cardboard_backend"
    code = {
        str(p.relative_to(packaged))
        for p in packaged.rglob("*")
        if p.is_file() and not p.is_relative_to(packaged / "vectorcraft")
    }
    required = {
        "__init__.py",
        "cardboard-ai",
        "print-source.json",
        "migrations/001_projects.psql",
        "migrations/002_review.psql",
        *(
            "app/" + x + ".py"
            for x in (
                "__init__",
                "model",
                "examples",
                "studies",
                "thumbnail",
                "pieces",
                "labels",
                "placement_guide",
                "plans",
                "bundle",
                "fabrication",
            )
        ),
    }
    assert code == required, code.symmetric_difference(required)
    return dict(
        overlay=overlay,
        files=dict(backend=len(gateway), viewer=len(web), studio=len(public), localViewer=len(local) - 1),
        fullViewerInventory=(len(local) - 1 == len(web)),
        viewerSHA256=sha(site / "viewer-release.json"),
        adapterSHA256=sha(packaged / "cardboard-ai"),
        appModules=sorted(code),
    )


def check_private(private):
    """The platform has one pre-existing permissions DB, with no project data."""
    allowed = "gateway/storage-state/permissions.sqlite3"
    stores = []
    files = []
    for path in private.rglob("*"):
        if not path.is_file():
            continue
        member = path.relative_to(private).as_posix()
        files.append(member)
        with path.open("rb") as f:
            kind = f.read(16)
        assert not kind.startswith((b"\x89PNG", b"%PDF-", b"PK\x03\x04")), member
        if kind == b"SQLite format 3\0" or path.suffix in {".sqlite3", ".sqlite", ".db"}:
            stores.append(member)
    expected = {
        allowed,
        "gateway/.development.lock",
        "gateway/development.json",
        "gateway/storage-state/.storage.lock",
        "issuer/issuer.pem",
        "services.conf",
    }
    assert set(files) == expected, set(files).symmetric_difference(expected)
    assert stores == [allowed], stores
    with sqlite3.connect((private / allowed).as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        tables = [
            name for (name,) in db.execute("SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name")
        ]
    assert tables == ["admission_authority", "home_volume", "metadata", "tree_authority"], tables
    return dict(files=sorted(files), platformPermissions=tables)


def exercise(section, pw, stack, folder, args):
    if section in SIZES:
        journey.exercise(pw, stack, folder, section)
        verify_journey(folder, args.cli)
        sheets = list((folder / "reopen").glob("*.ai"))
        assert len(sheets) == 3
        vectorcraft.compare(pw, stack, folder / "vectorcraft", sheets, args.cli)
    elif section == "studies":
        studies.exercises(pw, stack, folder, args.cli)
    elif section == "fabrication":
        fabrication.exercises(pw, stack, folder, args.cli)
        fabrication.varied(pw, stack, folder / "scales", args.cli)
        sheets = list(folder.glob("*.ai"))
        assert len(sheets) == 6
        vectorcraft.compare(pw, stack, folder / "vectorcraft", sheets, args.cli)
    elif section == "labels":
        assembly_labels.exercise(pw, stack, folder, args.cli)
    elif section == "recovery":
        recovery.restore_and_rollback(pw, stack, folder, args.previous_backend, args.previous_viewer)
    elif section == "missing":
        recovery.unavailable(pw, stack, folder)
    elif section == "retire":
        database.retirement(pw, stack, folder)
    elif section == "demo":
        record.show(pw, stack, folder, args.cli)
    else:
        checks = {
            "editor": [workshop.editor, workshop.layout, workshop.gesture, workshop.limits],
            "manual": [manual_save.saves, manual_save.settings, manual_save.windows, manual_save.restart],
            "privacy": [
                privacy.direct,
                privacy.lifecycle,
                privacy.authorization,
                privacy.late_preview,
                privacy.quick_close,
                database.pagination,
            ],
            "faults": [adversity.interrupted, adversity.stale, adversity.outages],
        }
        for check in checks[section]:
            print("  ", check.__name__, flush=True)
            check(pw, stack, folder / check.__name__)


def evidence(folder):
    logs = [read(t) for t in folder.rglob("traffic.json")]
    assert logs
    for traffic in logs:
        for key in ("external", "failed", "unexpected", "errors"):
            assert not traffic[key], (key, traffic[key])
    kits = [k for file in folder.rglob("geometry.json") for k in read(file).values()]
    return dict(
        chromium=sorted({t["chromium"] for t in logs}),
        sessions=len(logs),
        screenshots=len(list(folder.rglob("*.png"))),
        kits=len(kits),
        aiReopened=sum(len(k["laser"]) for k in kits),
        webReopened=sum(len(read(path)) for path in folder.rglob("vectorcraft.json")),
        observedOperations=sum(len(t["operations"]) for t in logs),
        intentionalFaultEvents=sum(len(t["faults"]) for t in logs),
        unexpectedErrors=0,
        externalRequests=0,
    )


def qualify(args):
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")
    os.umask(0o077)
    args.work.mkdir(parents=True, mode=0o700)
    args.cli = args.cli.resolve(strict=True)
    sections = args.section or SECTIONS
    assert len(sections) == len(set(sections))
    versions = {
        k: importlib.metadata.version(k) for k in ("playwright", "psycopg", "pymupdf", "imageio-ffmpeg")
    }
    versions.update(
        python=sys.version,
        postgres=subprocess.check_output(["pg_ctl", "--version"], text=True).strip(),
        cliSHA256=sha(args.cli),
    )
    result = {
        "requested": sections,
        "started": datetime.now(UTC).isoformat(),
        "versions": versions,
        "passed": {},
    }
    output = args.work / "results.json"
    write_result(output, result)
    print("Checking release and gateway files", flush=True)
    result["input"] = check_release(args.backend, args.viewer)
    if "recovery" in sections:
        assert (
            sha(args.previous_viewer / "viewer-release.json") == result["input"]["overlay"]["previousRelease"]
        )
        assert (
            build.files(args.previous_backend) == read(args.backend.parent / "build.json")["previousBackend"]
        )
        result["previousBackendRunner"] = sha(args.previous_backend / "run_development.py")
    with sync_playwright() as pw:
        for section in sections:
            print("Starting", section, flush=True)
            start = time.monotonic()
            stack = Stack(
                args.backend, args.viewer, args.work / section, port=args.port, python=args.python.absolute()
            )
            result["current"] = section
            write_result(output, result)
            folder = stack.root / "proof"
            with stack.running(install_app=section != "missing"):
                exercise(section, pw, stack, folder, args)
            proof = evidence(folder)
            proof["storage"] = check_private(stack.private)
            if section == "recovery":
                proof["restoredStorage"] = check_private(stack.root / "restore/private")
            proof["seconds"] = round(time.monotonic() - start, 2)
            result["passed"][section] = proof
            result.pop("current")
            write_result(output, result)
            print("Passed", section, proof["seconds"], "seconds", flush=True)
    # Recheck the complete serving trees to catch new files or public previews.
    assert check_release(args.backend, args.viewer) == result["input"]
    result["completed"] = datetime.now(UTC).isoformat()
    result["fullRun"] = set(sections) == set(SECTIONS)
    write_result(output, result)
    print("Verified", len(sections), "sections. Evidence in", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("backend", "viewer", "previous-backend", "previous-viewer", "python", "cli", "work"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--port", type=int, default=18475)
    parser.add_argument(
        "--section", choices=SECTIONS, action="append", help="Repeat to select sections. Default runs all."
    )
    qualify(parser.parse_args())
