"""Create an additive GuitarCraft edition or update the tool selector, guest recovery or QCodex notes.

Run after build_guitarcraft_edition.mjs. The output contains only new or
changed public files. Apply it with new inodes over a copy of the old viewer.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from assemble_public_safety import retain_menu
from component_sources import read_pins, verify_release
from verify_viewer_apps import verify_site

ROOT = Path(__file__).resolve().parents[1]
CATALOG = 'assets/desktop/apps.json'
MARKER = 'assets/desktop/cache-manifest.json'
PROFILE = 'viewer-profile.json'
BUILD = 'viewer-build.json'
RELEASE = 'viewer-release.json'
DESKTOP = 'platform/desktop'
AFFECTED = ('apps/guitarcraft', 'apps/files', 'apps/qcodex', DESKTOP)
SOURCE_FILES = ('app.js', 'desktop-apps.js')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(content):
    return sha256(content).hexdigest()


def info(data):
    return {'bytes': len(data), 'sha256': digest(data)}


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()


def git(repo, *args):
    return subprocess.check_output(['git', '-C', repo, *args])


def outside_recovery(source):
    prefix, entry, rest = source.partition(b'async function recoverDesktopSession(){')
    _, end, suffix = rest.partition(b'function loadAccountPanelPins(){')
    require(entry and end, 'Unknown desktop recovery boundaries')
    return prefix, suffix


def assemble(previous, expected, compiled, output, desktop, profile_only=False, recovery_only=False, memory_only=False):
    app_only = profile_only or memory_only
    refresh = app_only or recovery_only
    require(sum((profile_only, recovery_only, memory_only)) <= 1, 'Choose one incremental update')
    release_bytes = (previous / RELEASE).read_bytes()
    require(digest(release_bytes) == expected, 'Selected release changed')
    release = json.loads(release_bytes)
    verify_release(release)
    rows = {e['path']: e for e in release['files']}
    require(len(rows) == len(release['files']), 'Duplicate release file')

    def read(name):
        path = previous / name
        data = path.read_bytes()
        require(not path.is_symlink() and rows[name] == {'path': name, **info(data)}, name)
        return data

    def put(name, data):
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(data)
        rows[name] = {'path': name, **info(data)}

    build, profile, catalog, marker = (json.loads(read(name)) for name in (BUILD, PROFILE, CATALOG, MARKER))
    bootstrap = read('bootstrap.js')
    require(marker['id'] == digest(bootstrap + read(PROFILE) + read(CATALOG)), 'Old edition marker')
    require(build['appOverlays'] == release['appOverlays'], 'Edition history mismatch')
    require(build['apps'] == profile['apps'] == release['apps'], 'Old launcher order')
    for key in ('apps', 'qcodexEditors'):
        require(profile[key].count('guitarcraft') == int(refresh), 'Unexpected GuitarCraft status in ' + key)
    parent = git(ROOT, 'rev-parse', 'HEAD').decode().strip()
    pins = read_pins(ROOT)
    selected = {p: pins[p]['commit'] for p in AFFECTED}
    require(git(desktop, 'rev-parse', 'HEAD').decode().strip() == selected[DESKTOP], 'Desktop revision')
    old_desktop = release['components'][DESKTOP]
    for rel in ('apps/photocraft', 'apps/deckcraft', 'apps/gridcraft', 'apps/solidcraft',
                'apps/wordcraft', 'apps/pdfcraft', 'apps/pohoda', 'apps/terminal', 'apps/terminal-arm64',
                'apps/notebook', 'apps/text', 'platform/runtime'):
        require(release['components'][rel] == pins[rel]['commit'], 'Recheck imported component ' + rel)

    last = release['appOverlays'][-1]
    sources = {item['path']: item['sha256'] for item in build['sourceInputs']}
    require(len(sources) == len(build['sourceInputs']), 'Duplicate source')
    compiled_inputs = json.loads((compiled / 'sources.json').read_bytes())
    changes = {}
    for path, value in compiled_inputs.items():
        if value == sources.get(path):
            continue
        if path.startswith(('apps/guitarcraft/webos/', 'apps/qcodex/')) or path in (
                'apps/files/src/open-document.mjs', 'assembly/viewer/account-app.mjs',
                'assembly/viewer/file-associations.mjs'):
            changes[path] = value
        elif path == 'apps/pohoda/lib/client/forecast-command.ts':
            # The previous manifest recorded an older hash than the live bundle.
            # Accept only the exact source from the retained weather release.
            matching = [step for step in build['appOverlays']
                        if step.get('components', {}).get('apps/pohoda') == pins['apps/pohoda']['commit']
                        and step.get('sourceInputs', {}).get(path, {}).get('current') == value]
            require(matching, 'Unexpected weather input')
            changes[path] = value
        else:
            raise ValueError('Unreviewed build input ' + path)
    if refresh:
        if memory_only:
            expected_inputs = {'apps/qcodex/' + name for name in (
                'catalog-profile.mjs', 'desktop.mjs', 'index.mjs', 'openviking-mcp.mjs')}
            require(set(changes) == expected_inputs, 'Unexpected QCodex memory inputs')
            for path in expected_inputs:
                pinned = git(ROOT / 'apps/qcodex', 'show',
                             selected['apps/qcodex'] + ':' + path.removeprefix('apps/qcodex/'))
                require(digest(pinned) == changes[path], 'QCodex source mismatch at ' + path)
        elif profile_only:
            require(set(changes) == {'apps/qcodex/catalog-profile.mjs'}, 'Only the catalog selector may change')
        else:
            require(not changes, 'Application inputs changed during guest recovery update')
        component = 'apps/qcodex' if app_only else DESKTOP
        require({p for p in selected if selected[p] != release['components'].get(p)} == {component},
                'Unexpected component changes')
        selected = {component: selected[component]}
    else:
        for name in ('apps/guitarcraft/webos/native-catalog.json', 'apps/qcodex/guitarcraft-mcp.mjs',
                     'apps/files/src/open-document.mjs', 'assembly/viewer/file-associations.mjs'):
            require(name in changes, 'Missing input ' + name)
    for path in ('scripts/build_guitarcraft_edition.mjs', 'scripts/assemble_guitarcraft.py'):
        revision = digest(git(ROOT, 'show', 'HEAD:' + path))
        if sources.get(path) != revision:
            changes[path] = revision

    shell = {}
    for name in (() if app_only else SOURCE_FILES):
        path = 'active-system/' + name
        old = git(desktop, 'show', old_desktop + ':' + path)
        data = git(desktop, 'show', selected[DESKTOP] + ':' + path)
        require(sources[DESKTOP + '/' + path] == digest(old), 'Desktop source drift')
        if recovery_only:
            if name != 'app.js':
                require(old == data == read(name), 'Only desktop session recovery may change')
                continue
            require(old != data and outside_recovery(old) == outside_recovery(data),
                    'Unexpected changes outside desktop session recovery')
        changes[DESKTOP + '/' + path] = digest(data)
        if name == 'app.js':
            data = retain_menu(old, read(name), data)
        else:
            require(old == read(name), 'Desktop host drift')
        shell[name] = data
    output.mkdir()
    installed = {app['id']: app for app in catalog['apps']}
    require(len(installed) == len(catalog['apps']), 'Duplicate bundle')
    bundles = {}
    for name in ('files', 'qcodex', 'guitarcraft'):
        old = installed.get(name)
        require((old is None) == (name == 'guitarcraft' and not refresh), 'Unexpected prior app ' + name)
        directory = compiled / name
        required = {'index.mjs', 'studio_bg.wasm', 'NOTICE.txt'} if name == 'guitarcraft' else {'index.css', 'index.mjs'}
        require({p.name for p in directory.iterdir()} == required, 'Unexpected files for ' + name)
        payload = {key: (directory / key).read_bytes() for key in sorted(required, key=str.casefold)}
        if refresh and name != 'qcodex':
            require(old['files'] == {key: info(value) for key, value in payload.items()},
                    'Unrelated bundle changed ' + name)
            continue
        if old:
            require(old['styles'] == ['index.css'] and old['files']['index.css'] == info(payload['index.css']),
                    'Review changed style ' + name)
            for key, desc in old['files'].items():
                if key in required:
                    continue
                require(name == 'qcodex' and key.startswith('licenses/') and '..' not in key.split('/'),
                        'Unexpected prior asset ' + key)
                data = read(old['path'].removesuffix('index.mjs') + key)
                require(info(data) == desc, 'License drift')
                payload[key] = data
        inventory = {key: info(value) for key, value in payload.items()}
        if recovery_only:
            require(old['files'] == inventory, 'QCodex must remain unchanged')
            continue
        bundle = digest(encode(inventory))
        prefix = f'assets/desktop/apps/{name}/{bundle}/'
        for key, value in payload.items():
            require(prefix + key not in rows, 'Retain earlier bundles')
            put(prefix + key, value)
        bundles[name] = {'previous': old['bundleSHA256'] if old else None, 'current': bundle}
        installed[name] = dict(id=name, kind='browser', path=prefix + 'index.mjs', **inventory['index.mjs'],
                               bundleSHA256=bundle, files=inventory, styles=old['styles'] if old else [])
    catalog['apps'] = list(installed.values())
    if refresh:
        # Include this unchanged input so the standalone output can be verified.
        shell[PROFILE] = read(PROFILE)
    else:
        profile['apps'].insert(profile['apps'].index('oxiguitar') + 1, 'guitarcraft')
        build['apps'] = release['apps'] = profile['apps']
        profile['qcodexEditors'].append('guitarcraft')
        shell[PROFILE] = encode(profile) + b'\n'
    shell[CATALOG] = encode(catalog) + b'\n'
    if recovery_only:
        require(shell[CATALOG] == read(CATALOG), 'Catalog must remain unchanged')
    marker.update(release=parent, id=digest(bootstrap + shell[PROFILE] + shell[CATALOG]))
    shell[MARKER] = encode(marker) + b'\n'
    stage = 'guitarcraft-score-exports' if profile_only else 'guitarcraft-webos'
    if memory_only:
        stage = 'qcodex-openviking-notes'
    elif recovery_only:
        stage = 'guitarcraft-guest-recovery'
    overlay = dict(stage=stage, parentCommit=parent, previousRelease=expected, components=selected,
                   catalogSHA256=digest(shell[CATALOG]), bundles=bundles,
                   runtime={p: {'previous': rows[p]['sha256'], 'current': digest(data)} for p, data in shell.items()},
                   sourceInputs={p: {'previous': sources.get(p), 'current': h} for p, h in sorted(changes.items())},
                   changedSources=sorted(changes.keys() & sources.keys()),
                   addedSources=sorted(changes.keys() - sources.keys()))
    for field in ('openWebUIAssetsSHA256', 'aiChatAssetsSHA256', 'qcodexGuest'):
        overlay[field] = last[field]
    build['appOverlays'] = release['appOverlays'] = [*build['appOverlays'], overlay]
    build['sourceInputs'] = [{'path': p, 'sha256': h} for p, h in sorted((sources | changes).items())]
    for name, data in shell.items():
        put(name, data)
    put(BUILD, encode(build) + b'\n')
    release['components'].update(selected)
    release['sourceObjectFormats']['apps/guitarcraft'] = 'sha1'
    release['lockedSources']['apps/qcodex'] = pins['apps/qcodex']
    release['files'] = [rows[k] for k in sorted(rows)]
    verify_release(release)
    result = encode(release) + b'\n'
    (output / RELEASE).write_bytes(result)
    counts = verify_site(output, json.loads(git(ROOT, 'show', 'HEAD:apps/launchers.json')))
    print(json.dumps(dict(previous=expected, candidate=digest(result), parent=parent,
                          marker=marker['id'], bundles=bundles, counts=counts)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous', type=Path)
    parser.add_argument('expected', help='SHA-256 of the previous viewer-release.json')
    parser.add_argument('compiled', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--desktop', type=Path, default=ROOT / DESKTOP)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--profile-only', action='store_true',
                      help='Update the browser catalog selector on an existing GuitarCraft edition')
    mode.add_argument('--memory-only', action='store_true',
                      help='Add signed OpenViking notes without changing editors or the guest')
    mode.add_argument('--recovery-only', action='store_true',
                      help='Update guest recovery without changing any application bundle')
    assemble(**vars(parser.parse_args()))
