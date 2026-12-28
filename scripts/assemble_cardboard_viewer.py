"""Add the Cardboard workshop and a four-app desktop to a verified WebOS release.

The output is an overlay. Install changed files with new inodes under a new
release root. Never overwrite any member of the previous release.
"""
import argparse
import json
from pathlib import Path
import re

from assemble_guitarcraft import (BUILD, CATALOG, DESKTOP, MARKER, PROFILE, RELEASE,
                                 ROOT, digest, encode, git, info, require)
from assemble_public_safety import retain_menu
from component_sources import read_pins, verify_release, verify_checkout
from verify_viewer_apps import check_apps, verify_site

ID = 'cardboard-studio'
APP = 'apps/' + ID
BRIDGE = 'assembly/viewer/binary-studio.mjs'
SOURCE = ('webos', 'app/static/vendor', 'app/static/geometry.js', 'app/static/pieces.js',
          'app/static/canvas-preview.js', 'app/static/preview-renderer.js',
          'app/static/tiled-viewer.js', 'app/static/viewer.js', 'LICENSE')


def assemble(previous, expected, output, desktop, app):
    release_data = (previous / RELEASE).read_bytes()
    require(digest(release_data) == expected, 'Expected base release has changed')
    release = json.loads(release_data)
    verify_release(release)
    rows = {row['path']: row for row in release['files']}
    require(len(rows) == len(release['files']), 'Duplicate paths')
    require(not output.exists() and not output.is_symlink(), 'Choose an empty output path')
    require(not output.resolve().is_relative_to(previous.resolve()), 'Keep base immutable')

    def read(name):
        p = previous / name
        data = p.read_bytes()
        require(not p.is_symlink() and rows[name] == {'path': name, **info(data)}, name)
        return data

    def put(name, data):
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(data)
        rows[name] = {'path': name, **info(data)}

    build, catalog, profile, marker = (json.loads(read(n)) for n in (BUILD, CATALOG, PROFILE, MARKER))
    require(marker['id'] == digest(read('bootstrap.js') + read(PROFILE) + read(CATALOG)), 'Old marker')
    require(build['appOverlays'] == release['appOverlays'], 'Overlay history')
    require(build['apps'] == profile['apps'] == release['apps'], 'Launcher order')
    refresh = ID in profile['apps']
    require(refresh == (APP in release['components']), 'Unpaired component and launcher')
    require({'files', 'account-management', 'vectorcraft', 'chiralcraft'} <= set(profile['apps']),
            'Incomplete desktop')
    entries = [i for i, a in enumerate(catalog['apps']) if a['id'] == ID]
    require(len(entries) == int(refresh), 'Unpaired Cardboard registry')
    previous_bundle = None
    if refresh:
        # Keep previous content-addressed files intact for existing browser tabs.
        # Authenticate all members before carrying the prior entry forward.
        entry = catalog['apps'][entries[0]]
        previous_bundle = entry['bundleSHA256']
        old_base = 'assets/desktop/apps/' + ID + '/' + previous_bundle + '/'
        require(digest(encode(entry['files'])) == previous_bundle, 'Existing bundle digest')
        require(entry['path'] == old_base + 'index.mjs' and entry['kind'] == 'browser',
                'Existing Cardboard entry')
        require({p.removeprefix(old_base) for p in rows if p.startswith(old_base)}
                == set(entry['files']), 'Existing bundle inventory')
        for path, details in entry['files'].items():
            require(re.fullmatch(r'[a-zA-Z0-9_@+./-]+', path) and '..' not in path
                    and not path.startswith('/'), 'Unexpected existing asset')
            require(info(read(old_base + path)) == details, 'Existing asset changed ' + path)
        read('cardboard.html')
    parent = git(ROOT, 'rev-parse', 'HEAD').decode().strip()
    pins = read_pins(ROOT)
    verify_checkout(desktop, pins[DESKTOP])
    verify_checkout(app, pins[APP])
    selected = {k: pins[k]['commit'] for k in (APP, DESKTOP)}
    old_desktop = release['components'][DESKTOP]
    prior = release['appOverlays'][-1]
    sources = {item['path']: item['sha256'] for item in build['sourceInputs']}
    require(len(sources) == len(build['sourceInputs']), 'Duplicate source')
    changes, shell = {}, {}
    updated = git(desktop, 'diff', '--name-only', old_desktop, selected[DESKTOP],
                  '--', 'active-system').decode().splitlines()
    public_paths = {'active-system/app.js', 'active-system/bootstrap.js', 'active-system/cardboard.html'}
    if refresh:
        require(set(updated) <= {'active-system/app.js'}, 'Unexpected desktop refresh inputs')
    else:
        require(public_paths <= set(updated) <= public_paths | {'active-system/assets/desktop/panel-pins.mjs'},
                'Unexpected desktop inputs')
    for path in updated:
        name = path.removeprefix('active-system/')
        source = DESKTOP + '/' + path
        data = git(desktop, 'show', selected[DESKTOP] + ':' + path)
        changes[source] = digest(data)
        if name == 'cardboard.html':
            require(name not in rows and source not in sources, 'Cardboard entry already present')
        else:
            old = git(desktop, 'show', old_desktop + ':' + path)
            require(sources[source] == digest(old), 'Desktop source drift at ' + path)
            if name == 'app.js':
                data = retain_menu(old, read(name), data)
            else:
                require(old == read(name), 'Unexpected prior runtime at ' + name)
        shell[name] = data
    payload = {}
    names = git(app, 'ls-tree', '-r', '--name-only', selected[APP], '--', *SOURCE).decode().splitlines()
    for path in names:
        name = path.removeprefix('webos/').replace('app/static/', 'workshop/', 1)
        require(re.fullmatch(r'[a-zA-Z0-9_@+./-]+', name) and '..' not in name
                and not name.startswith('/') and name not in payload, 'Unexpected asset ' + path)
        data = git(app, 'show', selected[APP] + ':' + path)
        payload[name] = data
        changes[APP + '/' + path] = digest(data)
    bridge = git(ROOT, 'show', 'HEAD:' + BRIDGE)
    require(digest(bridge) == sources[BRIDGE], 'Existing signed project bridge changed')
    payload['binary-studio.mjs'] = bridge
    for path in ('scripts/assemble_cardboard_viewer.py', 'scripts/build_viewer.mjs'):
        changes[path] = digest(git(ROOT, 'show', 'HEAD:' + path))
    require({'index.mjs', 'workshop/index.html', 'pdfjs/pdf.min.mjs', 'workshop/pdf-worker.mjs'}
            <= payload.keys(), 'Incomplete bundle')
    inventory = {n: info(data) for n, data in sorted(payload.items(), key=lambda kv: kv[0].lower())}
    bundle = digest(encode(inventory))
    base = 'assets/desktop/apps/' + ID + '/' + bundle + '/'
    for name, data in payload.items():
        require(base + name not in rows, 'Unexpected previous bundle member')
        put(base + name, data)
    current_entry = dict(id=ID, kind='browser', path=base+'index.mjs', **inventory['index.mjs'],
                         bundleSHA256=bundle, files=inventory, styles=[])
    if refresh:
        catalog['apps'][entries[0]] = current_entry
    else:
        catalog['apps'].append(current_entry)
        profile['apps'].insert(profile['apps'].index('chiralcraft'), ID)
        build['apps'] = release['apps'] = profile['apps']
        shell[PROFILE] = encode(profile) + b'\n'
    shell[CATALOG] = encode(catalog) + b'\n'
    bootstrap = read('bootstrap.js') if refresh else shell['bootstrap.js']
    selection = read(PROFILE) if refresh else shell[PROFILE]
    marker.update(release=parent, id=digest(bootstrap + selection + shell[CATALOG]))
    shell[MARKER] = encode(marker) + b'\n'
    step = dict(stage='cardboard-studio', parentCommit=parent, previousRelease=expected, components=selected,
                appCommit=selected[APP], desktopCommit=selected[DESKTOP], bundleSHA256=bundle,
                vectorcraftEncoderSource=git(app, 'show', selected[APP] + ':laser/vectorcraft.rev').decode().strip(),
                catalogSHA256=digest(shell[CATALOG]), bundles={ID: dict(previous=previous_bundle, current=bundle)},
                runtime={n: dict(previous=rows.get(n, {}).get('sha256'), current=digest(data))
                         for n, data in shell.items()},
                sourceInputs={n: dict(previous=sources.get(n), current=v) for n, v in sorted(changes.items())},
                changedSources=sorted(sources.keys() & changes.keys()),
                addedSources=sorted(changes.keys() - sources.keys()))
    for name in ('openWebUIAssetsSHA256', 'aiChatAssetsSHA256', 'qcodexGuest'):
        step[name] = prior[name]
    build['appOverlays'] = release['appOverlays'] = [*build['appOverlays'], step]
    build['sourceInputs'] = [dict(path=k, sha256=h) for k, h in sorted((sources | changes).items())]
    for name, data in shell.items():
        put(name, data)
    put(BUILD, encode(build) + b'\n')
    release['components'].update(selected)
    release['sourceObjectFormats'][APP] = pins[APP]['objectFormat']
    release['files'] = [rows[k] for k in sorted(rows)]
    verify_release(release)
    result = encode(release) + b'\n'
    (output / RELEASE).write_bytes(result)
    launcher_catalog = json.loads(git(ROOT, 'show', 'HEAD:apps/launchers.json'))
    entry, = (a for a in launcher_catalog['apps'] if a['id'] == ID)
    require(entry == dict(id=ID, guest=False, path=['CAD', 'Cardboard Studio'], source=APP), 'Launcher')
    counts = (check_apps(release, build, profile, catalog, launcher_catalog) if refresh
              else verify_site(output, launcher_catalog))
    print(json.dumps(dict(previous=expected, candidate=digest(result), parent=parent,
                          marker=marker['id'], bundles=step['bundles'], counts=counts)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous', type=Path)
    parser.add_argument('expected', help='Exact SHA-256 of the base viewer-release.json')
    parser.add_argument('output', type=Path)
    parser.add_argument('--desktop', type=Path, default=ROOT / DESKTOP)
    parser.add_argument('--app', type=Path, default=ROOT / APP)
    assemble(**vars(parser.parse_args()))
