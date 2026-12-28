"""Build a private local fixture from a matched, code-only WebOS viewer and gateway."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = "f74859d177dbe7881d3b477b84823d2ca9ab57174965f8fb34b4ad48b53b1592"


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def files(root):
    result = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Local fixture contains a symlink")
        if path.is_file():
            result[path.relative_to(root).as_posix()] = checksum(path)
    return result


def build(args):
    if not __debug__:
        raise SystemExit("Enable assertions")
    os.umask(0o077)
    out = args.out.resolve()
    old = args.previous_viewer.resolve(strict=True)
    prior = args.previous_backend.resolve(strict=True)
    assert all(not out.is_relative_to(path) for path in (ROOT, old, prior)) and not out.exists()
    assert not (prior / "webos_cardboard_backend").exists()
    assert checksum(old / "viewer-release.json") == args.expected
    before = files(prior)
    base_members = files(old)
    out.mkdir(mode=0o700, parents=True)
    delta = out / "overlay"
    viewer = out / "public"
    backend = out / "backend"

    def run(script, *argv):
        subprocess.run([sys.executable, "-B", ROOT / "scripts" / script, *argv], check=True)

    run(
        "assemble_cardboard_viewer.py",
        old,
        args.expected,
        delta,
        "--desktop",
        args.desktop,
        "--app",
        args.app,
    )
    # Copy locally for destructive fault injection. No hard links into the input.
    shutil.copytree(old, viewer)
    for src in delta.rglob("*"):
        if src.is_file():
            dest = viewer / src.relative_to(delta)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.unlink(missing_ok=True)
            shutil.copy2(src, dest)
    shutil.copytree(prior, backend)
    for name in ("scripts/run_development.py", "deploy/backend-requirements.lock"):
        dest = backend / Path(name).name
        dest.unlink(missing_ok=True)
        dest.write_bytes(subprocess.check_output(["git", "-C", ROOT, "show", "HEAD:" + name]))
    adapter = ["--encoder", args.encoder, "--expected", args.encoder_sha] if args.encoder else []
    run(
        "package_cardboard.py",
        backend / "webos_cardboard_backend",
        "--app",
        args.app,
        "--vector",
        args.vector,
        *adapter,
    )
    assert before == files(prior) and base_members == files(old)
    info = dict(
        parent=subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"], text=True).strip(),
        previousViewer=args.expected,
        viewer=checksum(viewer / "viewer-release.json"),
        previousBackend=before,
        backend=files(backend),
        public=files(viewer),
        delta=files(delta),
    )
    assert info["public"] == {**base_members, **info["delta"]}
    (out / "build.json").write_text(json.dumps(info, indent=2, sort_keys=True) + "\n")
    if args.compare:
        assert json.loads(args.compare.read_bytes()) == info, "Build bytes differ"
    print("Private fixture", info["viewer"], len(info["public"]), "local viewer files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("previous-viewer", "previous-backend", "out"):
        parser.add_argument("--" + opt, type=Path, required=True)
    parser.add_argument("--app", type=Path, default=ROOT / "apps/cardboard-studio")
    parser.add_argument("--desktop", type=Path, default=ROOT / "platform/desktop")
    parser.add_argument("--vector", type=Path, default=ROOT / "apps/vectorcraft")
    parser.add_argument("--expected", default=BASE)
    parser.add_argument("--encoder", type=Path)
    parser.add_argument("--encoder-sha")
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    if bool(args.encoder) != bool(args.encoder_sha):
        parser.error("Use --encoder and --encoder-sha together")
    build(args)
