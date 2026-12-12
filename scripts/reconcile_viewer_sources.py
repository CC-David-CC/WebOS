"""Reconcile source pins for unchanged viewer bundles, preserving their actual build revisions."""
import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path

from component_sources import git, read_pins, verify_release
from verify_viewer_apps import verify_site

# Only these components ship a separately versioned server in this reconciliation.
SERVER_ROOTS = {'apps/webos-chat': {'server', 'tests'}, 'apps/workspace-wiki': {'server'},
                'apps/surveys': {'server'}}
DOCUMENTATION = {'README.md', 'WEBOS.md', 'docs'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def root_entries(snapshot, commit):
    """Reject partial git tree listings (including truncated API responses)."""
    if snapshot['oid'] != commit or not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Unexpected component revision')
    return tree_entries(snapshot['tree'], snapshot['tree']['oid'])


def tree_entries(tree, oid):
    if tree['oid'] != oid:
        raise ValueError('Unexpected Git tree')
    entries = tree['entries']
    result = {}
    raw = bytearray()
    for row in sorted(entries, key=lambda x: (x['name'] + ('/' if x['mode'] == 0o40000 else '')).encode()):
        name, mode, oid = row['name'], row['mode'], row['oid']
        if not name or '/' in name or '\x00' in name or name in result or not re.fullmatch('[0-9a-f]{40}', oid):
            raise ValueError('Invalid or duplicate Git tree entry')
        raw.extend(f'{mode:o} {name}\0'.encode() + bytes.fromhex(oid))
        result[name] = (mode, oid)
    if hashlib.sha1(f'tree {len(raw)}\0'.encode() + raw).hexdigest() != tree['oid']:
        raise ValueError('Incomplete or altered Git tree')
    return result


def compare(path, old, new, record, backend, inputs):
    previous = root_entries(record['deployed'], old)
    selected = root_entries(record['selected'], new)
    changed = {name for name in previous.keys() | selected.keys() if previous.get(name) != selected.get(name)}
    if not changed or changed - DOCUMENTATION - SERVER_ROOTS.get(path, set()):
        raise ValueError('Browser source changed or unexplained revision at ' + path)
    for name in changed:
        for tree in previous, selected:
            if name in tree and tree[name][0] != (0o100644 if name.endswith('.md') else 0o40000):
                raise ValueError('Unexpected object type at ' + path + '/' + name)
    if changed - DOCUMENTATION and backend['components'].get(path) != new:
        raise ValueError('Running backend does not match ' + path)
    if 'docs' in changed:
        a, b = [tree_entries(record['docs'][tag], tree['docs'][1]) if 'docs' in tree else {}
                for tree, tag in ((previous, 'deployed'), (selected, 'selected'))]
        if {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)} != {'webos-qa'}:
            raise ValueError('Unexpected change to packaged documentation at ' + path)
        changed.remove('docs')
        changed.add('docs/webos-qa')
    local = [name[len(path)+1:] for name in inputs if name.startswith(path + '/')]
    if not local or any(name == key or name.startswith(key+'/') for name in local for key in changed):
        raise ValueError('Missing or affected browser build inputs for ' + path)
    return sorted(changed)


def reconcile(release, build, registry, pins, proof):
    if release['appOverlays'] != build['appOverlays']:
        raise ValueError('Inconsistent build history')
    active = {a['id']: a['bundleSHA256'] for a in registry['apps']}
    retired = {app for stage in release['appOverlays'] for app in stage.get('deprecated', [])}
    if retired & active.keys():
        raise ValueError('Retired package is active')
    inputs = {row['path'] for row in build['sourceInputs']}
    changes = {}
    for path, previous in release['components'].items():
        if not path.startswith('apps/'):
            continue
        chosen = pins[path]['commit']
        if chosen == previous:
            continue
        app = path.split('/')[1]
        record = proof['trees'][path]
        delta = compare(path, previous, chosen, record, proof['backend'], inputs)
        if app not in retired and (app not in active or proof['bundles'].get(app) != active[app]):
            raise ValueError('Unverified browser bundle for ' + path)
        changes[path] = {'previous': previous, 'selected': chosen, 'changedRoots': delta,
                         'retainedBundleSHA256': active.get(app), 'deprecated': app in retired}
    if not changes or changes.keys() != proof['trees'].keys():
        raise ValueError('Reconciliation coverage does not match the release')
    for path, change in changes.items():
        release['components'][path] = change['selected']
    history = {'stage': 'source-reconciliation', 'previousRelease': proof['baseline'],
               'parentCommit': proof['parent'], 'verifiedComponents': {k: v['selected'] for k, v in changes.items()},
               'retainedBrowserSources': changes, 'backendManifestSHA256': proof['backend']['digest']}
    for document in (release, build):
        document['appOverlays'] = [*document['appOverlays'], history]
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('proof', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    proof = json.loads(args.proof.read_bytes())
    release_bytes = (args.baseline/'viewer-release.json').read_bytes()
    if digest(release_bytes) != proof['baseline']:
        parser.error('Baseline changed')
    if git(root, 'rev-parse', 'HEAD').decode().strip() != proof['parent']:
        parser.error('Check out the verified parent before producing the candidate')
    catalog = json.loads((root/'apps/launchers.json').read_bytes())
    verify_site(args.baseline, catalog)
    release = json.loads(release_bytes)
    verify_release(release)
    registry = json.loads((args.baseline/'assets/desktop/apps.json').read_bytes())
    build = json.loads((args.baseline/'viewer-build.json').read_bytes())
    changes = reconcile(release, build, registry, read_pins(root, proof['parent']), proof)
    def encode(value):
        return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))+'\n').encode()
    new_build = encode(build)
    row, = (r for r in release['files'] if r['path'] == 'viewer-build.json')
    row.update(bytes=len(new_build), sha256=digest(new_build))
    verify_release(release)
    if args.output.exists():
        parser.error('Choose a new output directory')
    with tempfile.TemporaryDirectory(dir=args.output.absolute().parent) as tmp:
        candidate = Path(tmp)/'candidate'
        (candidate/'assets/desktop').mkdir(parents=True)
        for name in ['assets/desktop/apps.json', 'viewer-profile.json', 'assets/desktop/cache-manifest.json']:
            data = (args.baseline/name).read_bytes()
            row, = (r for r in release['files'] if r['path'] == name)
            if digest(data) != row['sha256'] or len(data) != row['bytes']:
                parser.error('Unexpected baseline ' + name)
            (candidate/name).write_bytes(data)
        (candidate/'viewer-build.json').write_bytes(new_build)
        (candidate/'viewer-release.json').write_bytes(encode(release))
        result = verify_site(candidate, catalog)
        candidate.rename(args.output)
    print(json.dumps(dict(result, reconciled=len(changes), viewer=digest(encode(release)))))


if __name__ == '__main__':
    main()
