"""Create a metadata-only viewer delta for a source pin format rollout."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

from component_sources import git, read_pins, release_provenance, verify_release


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, separators=(',', ':'), ensure_ascii=False).encode() + b'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--baseline', type=Path, required=True, help='Directory containing the two published viewer manifests')
    parser.add_argument('--previous-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    release_data = (args.baseline / 'viewer-release.json').read_bytes()
    if digest(release_data) != args.previous_sha256:
        parser.error('Baseline release digest differs')
    release = json.loads(release_data)
    verify_release(release)
    build_data = (args.baseline / 'viewer-build.json').read_bytes()
    build_row, = (r for r in release['files'] if r['path'] == 'viewer-build.json')
    if build_row['sha256'] != digest(build_data) or build_row['bytes'] != len(build_data):
        parser.error('Baseline build metadata differs')
    build = json.loads(build_data)
    if build['apps'] != release['apps'] or len(set(build['apps'])) != len(build['apps']):
        parser.error('Resolve launcher differences before refreshing source metadata')
    parent = git(args.root, 'rev-parse', 'HEAD').decode().strip()
    previous = release['parentCommit']
    if build['parentCommit'] != previous:
        parser.error('Baseline manifests refer to different assemblies')
    subprocess.run(['git', '-C', str(args.root), 'merge-base', '--is-ancestor', previous, parent], check=True)
    pins = read_pins(args.root)
    old_pins = read_pins(args.root, previous)
    for path in release['components'].keys() - {'.'}:
        if pins.get(path) != old_pins.get(path):
            parser.error('A shipped component changed selection: ' + path)
    changed = {p.decode() for p in git(args.root, 'diff', '--name-only', '-z', previous, parent).split(b'\0') if p}
    source_digests = {row['path']: row['sha256'] for row in build['sourceInputs']}
    reused = changed.intersection(source_digests)
    if reused - {'scripts/build_viewer.mjs'}:
        parser.error('A packaged source input changed: ' + ', '.join(sorted(reused)))
    # Preserve the exact assembler that originally produced the reused browser bytes.
    for name in reused:
        origins = build.setdefault('retainedBuildInputs', {})
        origin = origins.get(name, previous)
        if digest(git(args.root, 'show', origin + ':' + name)) != source_digests[name]:
            parser.error('Cannot reproduce the retained build tool: ' + name)
        origins[name] = origin
    build['parentCommit'] = parent
    release['parentCommit'] = parent
    release['components']['.'] = parent
    release.update(release_provenance(release['components'], parent, pins))
    verify_release(release)
    new_build = encode(build)
    build_row.update(bytes=len(new_build), sha256=digest(new_build))
    new_release = encode(release)
    output = args.output.absolute()
    if output.exists():
        parser.error('Select a new output directory')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        result = Path(scratch) / 'result'
        result.mkdir()
        for name, data in [('viewer-build.json', new_build), ('viewer-release.json', new_release)]:
            (result / name).write_bytes(data)
        with tarfile.open(result / 'viewer-delta.tar', 'x') as archive:
            for name in ('viewer-build.json', 'viewer-release.json'):
                archive.add(result / name, arcname=name, recursive=False)
        result.rename(output)
    print(json.dumps({'parent': parent, 'previousViewer': args.previous_sha256,
                      'viewer': digest(new_release), 'changedFiles': 2}))


if __name__ == '__main__':
    main()
