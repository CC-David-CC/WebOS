"""Resolve Git component pins from the selected assembly tree or index."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlsplit

LOCK = 'component-sources.json'
SCHEMA = 'webos-component-sources/1'
SIZES = {'sha1': 40, 'sha256': 64}


def git(repo, *args):
    return subprocess.check_output(['git', '--no-optional-locks', '-C', str(repo), *args])


def object_format(oid):
    if isinstance(oid, str) and re.fullmatch('[0-9a-f]+', oid) and oid.strip('0'):
        for name, length in SIZES.items():
            if len(oid) == length:
                return name
    raise ValueError(f'Expected a full SHA-1 or SHA-256 Git object ID, got {oid!r}')


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate source pin key: {key}')
        result[key] = value
    return result


def validate_locked_source(path, pin):
    if not isinstance(pin, dict) or set(pin) != {'url', 'commit', 'objectFormat'}:
        raise ValueError(f'Invalid locked source at {path}')
    if object_format(pin['commit']) != pin['objectFormat']:
        raise ValueError(f'Commit length and object format disagree at {path}')
    if not isinstance(pin['url'], str):
        raise ValueError(f'Invalid repository URL at {path}')
    url = urlsplit(pin['url'])
    if url.scheme != 'https' or not url.hostname or url.username is not None or url.password is not None or not url.path.strip('/') or url.query or url.fragment:
        raise ValueError(f'Expected an HTTPS repository URL at {path}')


def read_pins(root, revision='HEAD'):
    """Read committed objects. An explicit ':' selects staged pins for preview builds."""
    if revision == ':':
        entries = git(root, 'ls-files', '--stage', '-z')
    else:
        commit = git(root, 'rev-parse', '--verify', '--end-of-options', revision + '^{commit}').decode().strip()
        entries = git(root, 'ls-tree', '-rz', '--full-tree', commit)
    tracked = set()
    pins = {}
    lock_oid = None
    for line in entries.split(b'\0'):
        if not line:
            continue
        metadata, name = line.split(b'\t', 1)
        mode, second, third = metadata.decode().split()
        if revision == ':' and third != '0':
            raise ValueError('Cannot build from an unresolved index')
        oid = second if revision == ':' else third
        path = os.fsdecode(name)
        tracked.add(path)
        if mode == '160000':
            pins[path] = {'objectFormat': object_format(oid), 'commit': oid}
        if path == LOCK:
            if mode != '100644':
                raise ValueError(f'{LOCK} must be a regular source file')
            lock_oid = oid
    if not lock_oid:
        return pins
    lock = json.loads(git(root, 'cat-file', 'blob', lock_oid), object_pairs_hook=unique_keys)
    if not isinstance(lock, dict) or set(lock) != {'schema', 'components'} or lock['schema'] != SCHEMA or not isinstance(lock['components'], dict):
        raise ValueError(f'Invalid {LOCK} schema')
    occupied = tracked | lock['components'].keys()
    parents = {str(ancestor) for name in occupied for ancestor in Path(name).parents}
    for path, pin in lock['components'].items():
        if not re.fullmatch(r'(apps|platform|engines|libraries|assets|tooling|legacy)/[a-zA-Z0-9][a-zA-Z0-9._-]*', path):
            raise ValueError(f'Invalid component checkout path: {path}')
        if path in tracked or path in parents or path.split('/')[0] in tracked:
            raise ValueError(f'Component overlaps a tracked path: {path}')
        validate_locked_source(path, pin)
        pins[path] = pin
    return pins


def release_provenance(components, parent_commit, pins):
    """Annotate packaged objects. Locked source-only components can precede a launcher."""
    formats = {path: object_format(oid) for path, oid in components.items()}
    formats['.'] = object_format(parent_commit)
    if components.get('.', parent_commit) != parent_commit:
        raise ValueError('Release parent commit disagrees with the root component')
    return {'sourceObjectFormats': formats,
            'lockedSources': {path: pin for path, pin in pins.items() if 'url' in pin}}


def verify_release(document):
    """Check source metadata in current or historical releases and their SHA-256 file inventory."""
    if document.get('schema') not in ('webos-existing-viewer-release/1', 'webos-viewer-backend/1'):
        raise ValueError('Unknown release schema')
    components = document['components']
    formats = release_provenance(components, document['parentCommit'], {})['sourceObjectFormats']
    if 'sourceObjectFormats' in document and document['sourceObjectFormats'] != formats:
        raise ValueError('Declared source object formats disagree with the released revisions')
    for name, source in document.get('lockedSources', {}).items():
        validate_locked_source(name, source)
    for row in document['files']:
        if not isinstance(row.get('sha256'), str) or not re.fullmatch('[0-9a-f]{64}', row['sha256']):
            raise ValueError(f'Invalid SHA-256 file digest at {row.get("path")}')
    return formats


def verify_checkout(repo, pin):
    if Path(git(repo, 'rev-parse', '--show-toplevel').decode().strip()).resolve() != repo.resolve():
        raise ValueError(f'Missing component checkout at {repo}')
    actual = git(repo, 'rev-parse', '--show-object-format=storage').decode().strip()
    if actual != pin['objectFormat']:
        raise ValueError(f'{repo} stores {actual} objects, expected {pin["objectFormat"]}')
    head = git(repo, 'rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
    if head != pin['commit']:
        raise ValueError(f'Checkout differs from its pinned commit: {repo}')


def checkout_source(root, path, pin):
    """Install a missing locked source atomically. Never replace a developer's work."""
    destination = root / path
    if destination.resolve() != destination:
        raise ValueError(f'Symlink in checkout path: {destination}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if not (destination / '.git').exists():
            raise ValueError(f'Checkout destination already exists: {destination}')
        if git(destination, 'config', '--get', 'remote.origin.url').decode().strip() != pin['url']:
            raise ValueError(f'Origin differs from the source lock at {path}')
        if git(destination, 'rev-parse', '--show-object-format=storage').decode().strip() != pin['objectFormat']:
            raise ValueError(f'Wrong object format at {path}')
        current = git(destination, 'rev-parse', 'HEAD').decode().strip()
        if current == pin['commit']:
            return
        if git(destination, 'status', '--porcelain', '--untracked-files=all'):
            raise ValueError(f'Commit or preserve local changes before updating {path}')
        # Preserve an independently edited detached commit as well as previous locked checkouts.
        if not git(destination, 'for-each-ref', '--contains', current, '--format=%(refname)'):
            git(destination, 'update-ref', 'refs/webos/retained/' + current, current)
        fetch_commit(destination, pin)
        return
    with tempfile.TemporaryDirectory(prefix='.webos-checkout-', dir=destination.parent) as scratch:
        repo = Path(scratch) / 'source'
        subprocess.run(['git', 'init', '-q', '--object-format=' + pin['objectFormat'], str(repo)], check=True)
        git(repo, 'remote', 'add', 'origin', pin['url'])
        fetch_commit(repo, pin)
        repo.rename(destination)


def fetch_commit(repo, pin):
    oid = pin['commit']
    git(repo, 'fetch', '--quiet', '--no-tags', 'origin', oid)
    if git(repo, 'cat-file', '-t', oid).strip() != b'commit':
        raise ValueError(f'{oid} is not a commit')
    git(repo, 'checkout', '-q', '--detach', oid)
    verify_checkout(repo, pin)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('list', 'checkout', 'verify', 'verify-release'))
    parser.add_argument('paths', nargs='*')
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--revision', default='HEAD')
    args = parser.parse_args()
    if args.action == 'verify-release':
        if len(args.paths) != 1:
            parser.error('Pass one viewer-release.json or backend-release.json')
        document = json.loads(Path(args.paths[0]).read_bytes(), object_pairs_hook=unique_keys)
        formats = verify_release(document)
        print(json.dumps({name: list(formats.values()).count(name) for name in SIZES}))
        return
    root = args.root.resolve()
    pins = read_pins(root, args.revision)
    if args.action == 'list':
        print(json.dumps(pins, sort_keys=True))
        return
    paths = args.paths or [path for path, pin in pins.items() if 'url' in pin]
    for path in paths:
        pin = pins.get(path)
        if pin is None:
            parser.error(f'Unknown component: {path}')
        if args.action == 'checkout':
            if 'url' not in pin:
                parser.error(f'Use git submodule update --init for {path}')
            checkout_source(root, path, pin)
        verify_checkout(root / path, pin)
        print(f'{path} {pin["objectFormat"]} {pin["commit"]}')


if __name__ == '__main__':
    main()
