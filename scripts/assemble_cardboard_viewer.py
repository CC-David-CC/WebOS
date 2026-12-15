"""Build a local Cardboard candidate over the catalog-matched public WebOS code archive.

The release contains unrelated static editor bundles with independent build
inputs. Retain them byte for byte. Never read from a running gateway.
"""
import argparse
import difflib
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import tarfile

from assemble_qualified_viewer import encode, git, load, record
from component_sources import read_pins, release_provenance, verify_checkout, verify_release
from verify_viewer_apps import check_apps

ROOT = Path(__file__).resolve().parents[1]
PREVIOUS = 'c862898a9658f5b5c1ae451f7e454a61f58f82483762475d700d33fa08287f1a'
DESKTOP_BASE = 'a702a8eee8dd3dba6f1780bc1492013796eaaebc'
APP = 'cardboard-studio'
OWNER = 'apps/' + APP
DESKTOP = 'platform/desktop'
PANEL = 'assets/desktop/panel-pins.mjs'
REGISTRY = 'assets/desktop/apps.json'
CACHE = 'assets/desktop/cache-manifest.json'
BRIDGE = 'assembly/viewer/binary-studio.mjs'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def hash_bytes(data):
    return sha256(data).hexdigest()


def desktop_overlay(archive, base, selected):
    """Replay the reviewed studio and signed-out recovery changes only.

    The public archive extended three account lists since the selected
    desktop base. Each addition has one unique surrounding line or prefix.
    The exact same transformation must reproduce the selected desktop.
    """
    old, new = base.splitlines(keepends=True), selected.splitlines(keepends=True)
    output = archive.splitlines(keepends=True)
    count = 0
    guest_fixed = False
    for tag, i, j, a, b in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        if tag == 'insert' and old[i-1].strip() == b'await refreshRecoveryPolicy(identityConfig);':
            require(not guest_fixed and new[a:b] == [
                b'    // The signed-out desktop is local. It has no server session to renew.\n',
                b"    if(currentSession?.public.kind==='anonymous'&&currentSession.trust?.level==='local')return;\n",
            ], 'Unexpected session recovery change')
            pos, = [n for n, row in enumerate(output) if row == old[i-1] and output[n+1] == old[i]]
            output[pos+1:pos+1] = new[a:b]
            guest_fixed = True
            continue
        require(b == a + 1 and b"'cardboard-studio'" in new[a], 'Unreviewed desktop changes')
        if tag == 'insert':
            pos, = [n for n, row in enumerate(output) if row == old[i-1]]
            output.insert(pos+1, new[a])
        else:
            key = b"'cardboard-studio',"
            require(tag == 'replace' and j == i + 1 and new[a].replace(key, b'', 1) == old[i],
                    'Unexpected change to desktop policy')
            left = new[a].split(key, 1)[0]
            right = old[i][old[i].index(b']'):] if b']' in old[i] else b''
            pos, = [n for n, row in enumerate(output) if row.startswith(left) and row.endswith(right)]
            output[pos] = left + key + output[pos][len(left):]
        count += 1
    require(count == 6 and guest_fixed, 'Check the studio and signed-out recovery insertions')
    return b''.join(output)


def files(root, rows):
    """Check every named file, hashing duplicate hard links once per pass."""
    checked, result = {}, {}
    for row in rows:
        name = row['path']
        p = root / name
        require(name not in result and not Path(name).is_absolute() and '..' not in Path(name).parts
                and p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root),
                'Unsafe, missing or duplicate asset ' + name)
        st = p.stat()
        key = st.st_dev, st.st_ino
        if key not in checked:
            checked[key] = record(p)
        require(checked[key] == {'bytes': row['bytes'], 'sha256': row['sha256']}, 'Changed asset ' + name)
        result[name] = checked[key]
    return result


def assemble(base, viewer, backend, output, archive, link):
    require(not output.exists() and not archive.exists(), 'Choose new outputs')
    parent = git(ROOT, 'rev-parse', 'HEAD').decode().strip()
    pins = read_pins(ROOT)
    for name in (OWNER, DESKTOP):
        verify_checkout(ROOT / name, pins[name])
    app, desktop = pins[OWNER]['commit'], pins[DESKTOP]['commit']
    previous = (base / 'viewer-release.json').read_bytes()
    require(hash_bytes(previous) == PREVIOUS, 'Use the December 12 launcher-deprecation public archive')
    release = json.loads(previous)
    verify_release(release)
    inventory = files(base, release['files'])
    receipt = load(backend / 'backend-release.json')
    verify_release(receipt)
    require(receipt['parentCommit'] == parent and receipt['components'][OWNER] == app and
            receipt['components']['apps/vectorcraft'] == pins['apps/vectorcraft']['commit'],
            'Use the matching pinned backend')
    files(backend, receipt['files'])
    build = load(base / 'viewer-build.json')
    registry = load(base / REGISTRY)
    profile = load(base / 'viewer-profile.json')
    cache = load(base / CACHE)
    check_apps(release, build, profile, registry)
    require(APP not in release['apps'], 'Cardboard already present')
    catalog = git(ROOT, 'show', 'HEAD:apps/launchers.json')
    entries = json.loads(catalog)
    candidate, = [row for row in entries['apps'] if row['id'] == APP]
    require(candidate == dict(id=APP, path=['CAD', 'Cardboard Studio'], guest=False, source=OWNER),
            'Unexpected launcher')
    previous_catalog = dict(entries, apps=[row for row in entries['apps'] if row['id'] != APP])
    require(hash_bytes((json.dumps(previous_catalog, indent=2, ensure_ascii=False)+'\n').encode()) ==
            release['appOverlays'][-1]['catalogSHA256'], 'Other launcher metadata changed')

    fixture = load(viewer / REGISTRY)
    require(fixture['hostAPI'] == registry['hostAPI'] and fixture['version'] == registry['version'],
            'Incompatible desktop loader')
    entry, = [row for row in fixture['apps'] if row['id'] == APP]
    bundle = hash_bytes(json.dumps(entry['files'], separators=(',', ':')).encode())
    prefix = f'assets/desktop/apps/{APP}/{bundle}/'
    require(entry['kind'] == 'browser' and bundle == entry['bundleSHA256'] and
            entry['path'] == prefix+'index.mjs' and entry['files']['index.mjs'] ==
            {'sha256': entry['sha256'], 'bytes': entry['bytes']}, 'Unverified Cardboard bundle')
    sources = {row['path']: row['sha256'] for row in load(viewer / 'viewer-build.json')['sourceInputs']}
    updates = {}
    inputs = {}
    for name, meta in entry['files'].items():
        require(not name.startswith('/') and '..' not in Path(name).parts and prefix+name not in inventory,
                'Invalid bundled file')
        data = (viewer / prefix / name).read_bytes()
        if name == 'binary-studio.mjs':
            source, original = BRIDGE, git(ROOT, 'show', parent+':'+BRIDGE)
        else:
            rel = ('app/static/'+name[9:] if name.startswith('workshop/') and
                   (name[9:].startswith('vendor/') or name[9:] in ('geometry.js', 'pieces.js', 'viewer.js', 'tiled-viewer.js'))
                   else name if name == 'LICENSE' else 'webos/'+name)
            source, original = OWNER+'/'+rel, git(ROOT / OWNER, 'show', app+':'+rel)
        require(data == original and hash_bytes(data) == meta['sha256'] == sources[source]
                and len(data) == meta['bytes'], 'Unverified source ' + source)
        updates[prefix+name] = data
        inputs[source] = hash_bytes(data)

    for path in ['app.js', PANEL]:
        src = 'active-system/'+path
        before = git(ROOT / DESKTOP, 'show', DESKTOP_BASE+':'+src)
        selected = git(ROOT / DESKTOP, 'show', desktop+':'+src)
        require(selected == (viewer / path).read_bytes(), 'Mismatched desktop ' + path)
        old = (base / path).read_bytes()
        if path == 'app.js':
            require(desktop_overlay(before, before, selected) == selected, 'Incomplete app overlay')
            updates[path] = desktop_overlay(old, before, selected)
        else:
            require(old == before, 'Panel settings have diverged')
            updates[path] = selected
        inputs[DESKTOP+'/'+src] = hash_bytes(selected)
    registry['apps'].append(entry)
    profile['apps'].append(APP)
    build['apps'] = profile['apps']
    build['browserStudioSources'][APP] = app
    original_inputs = {row['path']: row['sha256'] for row in build['sourceInputs']}
    build['sourceInputs'] = [{'path': key, 'sha256': value} for key, value in sorted((original_inputs | inputs).items())]
    overlay = dict(stage='cardboard-studio-local', previousRelease=PREVIOUS, parentCommit=parent,
                   catalogSHA256=hash_bytes(catalog), launcherCount=len(profile['apps']),
                   guestLaunchers=sum(row['guest'] for row in entries['apps']), browserBundles=len(registry['apps']),
                   bundleSHA256=bundle, appCommit=app, desktopCommit=desktop, desktopBase=DESKTOP_BASE,
                   preservedDesktopInput=inventory['app.js']['sha256'], desktopOutput=hash_bytes(updates['app.js']),
                   backendReceipt=record(backend / 'backend-release.json')['sha256'],
                   vectorcraftEncoderSource=pins['apps/vectorcraft']['commit'])
    build['appOverlays'].append(overlay)
    release['appOverlays'].append(overlay)
    cache['id'] = hash_bytes((PREVIOUS+parent).encode())
    updates.update({REGISTRY: encode(registry), 'viewer-profile.json': encode(profile),
                    'viewer-build.json': encode(build), CACHE: encode(cache)})
    for name, data in updates.items():
        inventory[name] = {'bytes': len(data), 'sha256': hash_bytes(data)}
    release.update(parentCommit=parent, apps=profile['apps'], browserStudioSources=build['browserStudioSources'],
                   qualificationStage='Local Cardboard Studio candidate',
                   files=[{'path': path, **meta} for path, meta in sorted(inventory.items())])
    release['components'].update({'.': parent, DESKTOP: desktop, OWNER: app})
    release.update(release_provenance(release['components'], parent, release['lockedSources']))
    verify_release(release)
    counts = check_apps(release, build, profile, registry, entries)
    updates['viewer-release.json'] = encode(release)
    output.mkdir(parents=True)
    for name in inventory:
        if name in updates:
            continue
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        (os.link if link else shutil.copyfile)(base / name, target)
    with tarfile.open(archive, 'x') as tar:
        for name, data in sorted(updates.items()):
            target = output / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            member = tar.gettarinfo(target, arcname=name)
            member.uid = member.gid = member.mtime = 0
            member.uname = member.gname = ''
            member.mode = 0o644
            with target.open('rb') as f:
                tar.addfile(member, f)
    require(hash_bytes((base / 'viewer-release.json').read_bytes()) == PREVIOUS, 'Base changed')
    print(json.dumps({**counts, **overlay, 'archive':record(archive), 'release':hash_bytes(updates['viewer-release.json']),
                      'changed':len(updates), 'files':len(inventory)}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('base', 'viewer', 'backend', 'output', 'archive'):
        parser.add_argument('--'+key, type=lambda name: Path(name).resolve(), required=True)
    parser.add_argument('--link', action='store_true', help='Hard-link retained assets from an immutable local code cache')
    assemble(**vars(parser.parse_args()))
