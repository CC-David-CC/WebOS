"""Materialize committed sources and build Cardboard against a verified viewer archive."""

import argparse
import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from component_sources import read_pins, verify_checkout

# Scope of the WebOS packager, files-preview, the desktop and npm workspaces.
# Other applications keep the immutable, independently checked browser bundles.
COMPONENTS = """
apps/account-management apps/accounting apps/asset-register apps/calculator
apps/cap-table apps/cardboard-studio apps/childcare apps/contracts apps/crm
apps/deckcraft apps/expenses apps/field-service apps/files apps/fleet
apps/fraction-farm apps/gpu-monitor apps/gridcraft apps/help apps/help-desk
apps/hiring apps/image-studio apps/inventory apps/invoicing apps/ledger
apps/legal-case-management apps/linux apps/market-math apps/math-path
apps/pdfcraft apps/pocket-conquest apps/pohoda apps/point-of-sale
apps/property-management apps/records apps/remote-desktop apps/rule-detective
apps/shifts apps/surveys apps/terminal apps/text apps/tile-islands
apps/time-tracking apps/turnover apps/vectorcraft apps/webos-chat
apps/word-weaver apps/wordcraft apps/workspace-wiki libraries/codemirror
libraries/craft-libs libraries/egui libraries/learning-game-core
platform/accounts platform/desktop platform/ledger platform/login
platform/runtime platform/storage
""".split()


def git(path, *args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-c", "core.hooksPath=/dev/null", "-C", path, *args], text=True
    ).strip()


def materialize(source, target, commit):
    """Local clean clones. Share immutable objects only, never a working file."""

    def clone(src, dest, revision):
        if not (src / ".git").exists() or Path(git(src, "rev-parse", "--show-toplevel")).resolve() != src:
            raise SystemExit("Initialize the pinned local source first: " + str(src))
        git(src, "cat-file", "-e", revision + "^{commit}")
        subprocess.run(
            [
                "git",
                "-c",
                "core.hooksPath=/dev/null",
                "clone",
                "--quiet",
                "--shared",
                "--no-checkout",
                "--no-tags",
                "--",
                src,
                dest,
            ],
            check=True,
        )
        git(dest, "checkout", "-q", "--detach", revision)
        if git(dest, "rev-parse", "HEAD") != revision:
            raise SystemExit("Wrong selected commit " + str(dest))

    clone(source, target, commit)
    pins = read_pins(target)
    for name in COMPONENTS:
        clone(source / name, target / name, pins[name]["commit"])
        verify_checkout(target / name, pins[name])
    return {name: pins[name]["commit"] for name in COMPONENTS}


def checksum(path):
    with path.open("rb") as f:
        return sha256(f.read()).hexdigest()


def build(args):
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    os.umask(0o077)
    out = args.out.resolve()
    if out.is_relative_to(ROOT) or out.exists():
        raise SystemExit("Use a new work directory outside the source tree.")
    out.mkdir(mode=0o700, parents=True)
    commit = git(ROOT, "rev-parse", "--verify", args.commit + "^{commit}")
    root = out / "source"
    print("Materializing", commit, flush=True)
    components = materialize(ROOT, root, commit)
    info = {"parent": commit, "sources": components, "commands": []}
    env = dict(
        os.environ,
        GIT_OPTIONAL_LOCKS="0",
        PYTHONDONTWRITEBYTECODE="1",
        CARGO_TARGET_DIR=str(out / "target"),
        CARGO_BUILD_JOBS=str(args.jobs),
    )
    if args.offline:
        env["CARGO_NET_OFFLINE"] = "true"

    def run(*command, cwd=root):
        record = list(map(str, command))
        info["commands"].append(record)
        print(" ".join(record), flush=True)
        subprocess.run(record, cwd=cwd, env=env, check=True)

    run("npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund", *(["--offline"] if args.offline else []))
    run(
        "node",
        "scripts/build_viewer.mjs",
        "--profile",
        "files-preview",
        "--cardboard-studio",
        "enabled",
        "--output",
        out / "viewer",
    )
    run(
        sys.executable,
        "scripts/package_viewer_backend.py",
        "--pinned-components",
        "--output",
        out / "backend",
        "--archive",
        out / "backend.tar.gz",
    )
    run(
        sys.executable,
        "scripts/assemble_cardboard_viewer.py",
        "--base",
        args.base.resolve(),
        "--viewer",
        out / "viewer",
        "--backend",
        out / "backend",
        "--output",
        out / "site",
        "--archive",
        out / "viewer-delta.tar",
        *(["--link"] if args.link else []),
    )
    run(sys.executable, "scripts/verify_viewer_apps.py", out / "site", "--catalog", "apps/launchers.json")
    run(sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_viewer_apps.py")
    run("node", "--test", "tests/workshop.test.mjs", cwd=root / "apps/cardboard-studio")
    desktop = root / "platform/desktop"
    run("node", "--test", *sorted((desktop / "tests").glob("*.test.mjs")), cwd=desktop)
    assert not git(root, "status", "--porcelain", "--untracked-files=all"), (
        "The fresh build changed source files."
    )
    binary = (out / "backend/webos_cardboard_backend/cardboard-ai").read_bytes()
    for path in (root, Path.home(), Path(env.get("CARGO_HOME", Path.home() / ".cargo"))):
        assert os.fsencode(path.resolve()) not in binary, "Local path in print adapter"
    info["hashes"] = {
        name: checksum(out / name)
        for name in (
            "viewer-delta.tar",
            "backend.tar.gz",
            "backend/webos_cardboard_backend/cardboard-ai",
            "backend/backend-release.json",
            "site/viewer-release.json",
            "site/viewer-build.json",
            "site/assets/desktop/apps.json",
        )
    }
    if args.compare:
        other = json.loads(args.compare.read_text())
        for field in ("parent", "sources", "hashes"):
            assert info[field] == other[field], (field, info["hashes"], other["hashes"])
        info["identical"] = True
    (out / "build.json").write_text(json.dumps(info, indent=2) + "\n")
    print("Verified", info["hashes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True, help="Local December 12 public WebOS code archive")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--commit", default="HEAD", help="Local parent commit")
    parser.add_argument(
        "--offline", action="store_true", help="Use local npm and Cargo dependency caches only"
    )
    parser.add_argument(
        "--link", action="store_true", help="Hard-link immutable retained assets on the same volume"
    )
    parser.add_argument("--compare", type=Path, help="Other clean build.json for byte-for-byte checks")
    parser.add_argument("--jobs", type=int, default=2, help="Cargo parallelism")
    build(parser.parse_args())
