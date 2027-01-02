"""Build a sparse, additive Craft update over the installed viewer and device registry.

The device overlay is separately served. Leave its launcher choices and its other
apps intact. New versioned engines keep all earlier URLs available to open tabs.
"""
import argparse
import hashlib
import json
from pathlib import Path

from component_sources import object_format, verify_release
from package_craft_engine import APPS, digest, encode, git, info, write
from verify_viewer_apps import check_apps

ROOT = Path(__file__).resolve().parents[1]
CATALOG = 'assets/desktop/apps.json'
MARKER = 'assets/desktop/cache-manifest.json'
PROFILE = 'viewer-profile.json'
RELEASE = 'viewer-release.json'
BUILD = 'viewer-build.json'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def assemble(base, device, output, expected, sources, preview=False, only=None,
             solidcraft_drafts=None, device_marker_catalog=None, cadcraft_pdf=None,
             solidcraft_account=None, prism_guide=None, motor_results=None):
    browser_pair = prism_guide if prism_guide is not None else motor_results
    if browser_pair is not None:
        import solidcraft_account_overlay
        browser_stage = 'prism-guide' if prism_guide is not None else 'motor-results'
        require(not (prism_guide is not None and motor_results is not None)
                and all(mode is None for mode in (only, solidcraft_drafts, device_marker_catalog,
                                                  cadcraft_pdf, solidcraft_account)),
                f'Use --{browser_stage} alone to keep every editor and account tool unchanged')
    if solidcraft_account is not None:
        import solidcraft_account_overlay
        solidcraft_account_overlay.validate_target(only, solidcraft_drafts, cadcraft_pdf)
    if cadcraft_pdf is not None:
        import cadcraft_pdf_overlay
        cadcraft_pdf_overlay.validate_target(only, solidcraft_drafts)
    require(device_marker_catalog is None or solidcraft_drafts is not None or solidcraft_account is not None,
            'A separate marker catalog requires a paired SolidCraft update')
    if solidcraft_drafts is not None:
        require(only == ['solidcraft'], 'Use --solidcraft-drafts with --only solidcraft')
        from solidcraft_draft_overlay import EDITOR, browser_entry, prepare
    data = (base / RELEASE).read_bytes()
    require(digest(data) == expected, 'Wrong base viewer')
    release = json.loads(data)
    verify_release(release)
    rows = {r['path']: r for r in release['files']}
    require(len(rows) == len(release['files']), 'Repeated path')
    public = output / 'public'
    parent = git(ROOT, 'rev-parse', 'HEAD')
    copies, changes, pins, bundles = {}, {}, {}, {}

    def read(path):
        data = (base / path).read_bytes()
        require(rows[path] == dict(path=path, **info(data)), 'Base changed ' + path)
        return data

    def put(path, data):
        write(public, path, data)
        rows[path] = dict(path=path, **info(data))

    def source_name(app):
        return ('libraries/' if app == 'craft-libs' else 'apps/') + app

    def pin(app):
        name = source_name(app)
        commit = git(sources / app, 'rev-parse', 'HEAD')
        if not preview:
            require(git(ROOT, 'rev-parse', 'HEAD:' + name) == commit, 'Check pin ' + app)
            require(not git(sources / app, 'status', '--porcelain', '--untracked-files=no'), 'Uncommitted ' + app)
        pins[name] = commit
        return commit

    build = json.loads(read(BUILD))
    profile = json.loads(read(PROFILE))
    original = read(CATALOG)
    registry = json.loads(original)
    bootstrap = read('bootstrap.js')
    prior = json.loads(read(MARKER))
    require(prior['id'] == digest(bootstrap + read(PROFILE) + original), 'Invalid base edition')
    require(build['appOverlays'] == release['appOverlays'], 'Overlays differ')
    device_original = (device / CATALOG).read_bytes()
    require(digest(device_original) == device.name, 'Wrong device catalog')
    device_registry = json.loads(device_original)
    device_profile = (device / PROFILE).read_bytes()
    device_marker = json.loads((device / MARKER).read_bytes())
    desktop_apps = {v['id']: v for v in registry['apps']}
    device_apps = {v['id']: v for v in device_registry['apps']}
    inputs = {e['path']: e['sha256'] for e in build['sourceInputs']}

    desktop_shell, device_shell, device_previous = {}, {}, {}

    def app_bundle(app, old=None, new=None, *, entry_point=None, stylesheet=None):
        entry = desktop_apps[app]
        previous = entry['bundleSHA256']
        require(digest(encode(entry['files'])) == previous, 'Invalid bundle ' + app)
        payload = {}
        for name, meta in entry['files'].items():
            data = read(str(Path(entry['path']).parent / name))
            require(meta == info(data), 'Bundle inventory ' + name)
            if name == 'index.css' and stylesheet is not None:
                data = stylesheet
            elif name == 'index.mjs' and entry_point is not None:
                data = entry_point
            elif name == 'index.mjs':
                def address(directory):
                    if app == 'solidcraft':
                        return ('engineDirectory: "' + directory + '"').encode()
                    return (directory + '/index.html').encode()

                src = address(old)
                require(data.count(src) == 1, 'Unexpected embedded URL for ' + app)
                data = data.replace(src, address(new))
            payload[name] = data
        require(stylesheet is None or payload.get('index.css') == stylesheet, 'Browser stylesheet missing')
        inventory = {name: info(data) for name, data in payload.items()}
        current = digest(encode(inventory))
        prefix = 'assets/desktop/apps/' + app + '/' + current + '/'
        for name, data in payload.items():
            require(prefix + name not in rows, 'Reused bundle path')
            put(prefix + name, data)
        entry.update(path=prefix + 'index.mjs', bundleSHA256=current, files=inventory,
                     **inventory['index.mjs'])
        device_apps[app].update(entry)
        bundles[app] = dict(previous=previous, current=current)

    inherited_marker = None
    if solidcraft_drafts is not None or solidcraft_account is not None:
        from solidcraft_draft_overlay import marker_source
        if solidcraft_account is not None:
            helper = 'scripts/solidcraft_draft_overlay.py'
            require(inputs.get(helper) == digest((ROOT / helper).read_bytes()), 'Unverified device marker helper')
        inherited_marker = marker_source(
            bootstrap, device_profile, device_original, device_marker, release['appOverlays'][-1],
            device_marker_catalog.read_bytes() if device_marker_catalog is not None else None)
    if solidcraft_drafts is not None:
        require(desktop_apps['qcodex'] == device_apps['qcodex'], 'Device QCodex override')
        extra, edited, desktop_shell, device_shell, device_previous = prepare(
            ROOT, sources, device, release, inputs, read, preview)
        pins.update(extra)
        changes.update(edited)
        bridge, script = browser_entry(solidcraft_drafts, sources, inputs, desktop_apps['qcodex'])
        changes.update(bridge)
        app_bundle('qcodex', entry_point=script)
        for item in ['scripts/build_solidcraft_drafts.mjs', 'scripts/solidcraft_draft_overlay.py']:
            changes[item] = digest((ROOT / item).read_bytes())

    if solidcraft_account is not None or browser_pair is not None:
        if browser_pair is not None:
            require(device_marker['id'] == digest(bootstrap + device_profile + device_original),
                    'Device edition does not match the installed launcher catalog')
        extra, bridge, scripts = solidcraft_account_overlay.prepare(
            ROOT, sources, browser_pair if browser_pair is not None else solidcraft_account,
            release, inputs, desktop_apps, device_apps,
            read(solidcraft_account_overlay.CATALOG), preview,
            guide_only=prism_guide is not None, motor_results=motor_results is not None)
        pins.update(extra)
        changes.update(bridge)
        app_bundle('qcodex', entry_point=scripts['index.mjs'], stylesheet=scripts['index.css'])
        item = 'scripts/solidcraft_account_overlay.py'
        changes[item] = digest((ROOT / item).read_bytes())

    if cadcraft_pdf is not None:
        require(device_marker['id'] == digest(bootstrap + device_profile + device_original),
                'Device edition does not match the installed launcher catalog')
        extra, bridge, scripts = cadcraft_pdf_overlay.prepare(
            ROOT, sources, cadcraft_pdf, release, inputs, desktop_apps, device_apps, preview)
        pins.update(extra)
        changes.update(bridge)
        for app, script in scripts.items():
            app_bundle(app, entry_point=script)
        for item in ['scripts/build_cadcraft_pdf.mjs', 'scripts/cadcraft_pdf_overlay.py']:
            changes[item] = digest((ROOT / item).read_bytes())

    for app in APPS:
        if browser_pair is not None or (only and app not in only):
            name = source_name(app)
            require(git(ROOT, 'rev-parse', 'HEAD:' + name) == release['components'][name],
                    'Unbuilt component pin changed ' + app)
            continue
        job = output / 'engines' / (app + '.json')
        if preview and not job.exists():
            continue
        item = json.loads(job.read_bytes())
        require(not item['preview'] or preview, 'Preview engine ' + app)
        key, old, new = item['key'], item['previous'], item['current']
        require(old == release[key] == build[key], 'Stale engine ' + app)
        require(desktop_apps[app] == device_apps[app], 'Device override ' + app)
        commit = pin(app)
        if not preview:
            require(commit == new['sourceCommit'], 'Stale engine build ' + app)
        # A newer wrapper can coexist with an older deployed engine.
        # Check the exact WebOS inputs of the bundle currently being reused.
        for name, h in inputs.items():
            if name.startswith('apps/' + app + '/webos/'):
                wanted = changes[EDITOR] if solidcraft_drafts is not None and name == EDITOR else h
                require(digest((sources / name.removeprefix('apps/')).read_bytes()) == wanted,
                        'Wrapper rebuild required for ' + name)
        if 'directory' in old:
            require(new['directory'] == app + '/' + new['receiptSHA256'], 'Directory hash')
            app_bundle(app, old['directory'], new['directory'])
        prefix = new.get('directory', app) + '/'
        receipt_name = prefix + 'component-build.json'
        receipt_bytes = (public / receipt_name).read_bytes()
        require(digest(receipt_bytes) == new['receiptSHA256'], 'Receipt hash')
        receipt = json.loads(receipt_bytes)
        require(receipt['sourceCommit'] == new['sourceCommit'] and receipt['component'] == app,
                'Wrong receipt ' + app)
        require(sum(r['bytes'] for r in receipt['files']) == new['bytes'], 'Engine size ' + app)
        require(not receipt.get('preview') or preview, 'Preview receipt ' + app)
        if not preview:
            require(receipt['sourceTree'] == git(sources / app, 'rev-parse', 'HEAD^{tree}'), 'Tree ' + app)
            require(digest((sources / app / 'Cargo.lock').read_bytes()) == receipt['cargoLockSHA256'], 'Lock ' + app)
        put(receipt_name, receipt_bytes)
        for row in receipt['files']:
            path = prefix + row['path']
            if path in item['copies']:
                previous = item['copies'][path]
                require(previous == old['directory'] + '/' + row['path'], 'Wrong source for copy')
                require(rows[previous] == dict(row, path=previous), 'Bad copy ' + previous)
                copies[path] = previous
            elif (public / path).is_file():
                with (public / path).open('rb') as f:
                    require(hashlib.file_digest(f, 'sha256').hexdigest() == row['sha256'] and
                            f.tell() == row['bytes'], 'Staged bytes differ at ' + path)
            else:
                require(rows.get(path) == dict(row, path=path), 'Unverified support file ' + path)
            rows[path] = dict(row, path=path)
        build[key] = release[key] = new
    if only or browser_pair is not None:
        require(git(ROOT, 'rev-parse', 'HEAD:libraries/craft-libs') == release['components']['libraries/craft-libs'],
                'Use a full refresh for shared libraries')
    else:
        pin('craft-libs')
    for filename in ['scripts/assemble_craft_refresh.py', 'scripts/package_craft_engine.py', 'scripts/build_craft_refresh.sh']:
        value = digest((ROOT / filename).read_bytes())
        if (solidcraft_drafts is None and cadcraft_pdf is None and solidcraft_account is None
                and browser_pair is None) or inputs.get(filename) != value:
            changes[filename] = value
    for name, commit in pins.items():
        release['components'][name] = commit
        release['sourceObjectFormats'][name] = object_format(commit)
    catalog = encode(registry) + b'\n'
    device_catalog = encode(device_registry) + b'\n'
    prior.update(release=parent, id=digest(bootstrap + read(PROFILE) + catalog))
    device_marker.update(release=parent, id=digest(bootstrap + device_profile + device_catalog))
    shell = {CATALOG: catalog, MARKER: encode(prior) + b'\n', **desktop_shell}
    step = dict(stage='craft-refresh', parentCommit=parent, previousRelease=expected,
                components=pins, catalogSHA256=digest(catalog), bundles=bundles,
                deviceCatalogSHA256=digest(device_catalog), previousDeviceCatalog=device.name,
                runtime={k: dict(previous=rows[k]['sha256'], current=digest(v)) for k, v in shell.items()},
                sourceInputs={k: dict(previous=inputs.get(k), current=v) for k, v in changes.items()},
                changedSources=sorted(inputs.keys() & changes.keys()), addedSources=sorted(changes.keys()-inputs.keys()))
    if cadcraft_pdf is not None:
        require(set(bundles) == {'qcodex', 'cadcraft'} and 'apps/cadcraft' in pins, 'Incomplete PDF workflow')
        step['stage'] = 'cadcraft-pdf'
    if solidcraft_account is not None:
        require(set(bundles) == {'qcodex', 'solidcraft'} and 'apps/solidcraft' in pins,
                'Incomplete SolidCraft account workflow')
        step['stage'] = 'solidcraft-account'
    if browser_pair is not None:
        require(set(bundles) == {'qcodex'} and set(pins) == {'apps/qcodex'}, 'Unexpected account bundle')
        step['stage'] = browser_stage
    if inherited_marker:
        step['inheritedDeviceMarker'] = inherited_marker
    if solidcraft_drafts is not None:
        require(set(bundles) == {'qcodex', 'solidcraft'}, 'Incomplete draft overlay')
        step['stage'] = 'solidcraft-drafts'
        step['deviceRuntime'] = {
            k: dict(previous=device_previous[k], current=digest(v)) for k, v in device_shell.items()
        }
    for name in ['openWebUIAssetsSHA256', 'aiChatAssetsSHA256', 'qcodexGuest']:
        step[name] = release['appOverlays'][-1][name]
    release['appOverlays'] = build['appOverlays'] = [*build['appOverlays'], step]
    build['sourceInputs'] = [dict(path=k, sha256=v) for k, v in sorted((inputs | changes).items())]
    put(BUILD, encode(build) + b'\n')
    for name, data in shell.items():
        put(name, data)
    if digest(device_catalog) != device.name:
        for name, payload in device_shell.items():
            write(output / 'device', name, payload)
        write(output / 'device', CATALOG, device_catalog)
        write(output / 'device', MARKER, encode(device_marker) + b'\n')
    else:
        device_marker = json.loads((device / MARKER).read_bytes())
    release['files'] = [rows[n] for n in sorted(rows)]
    verify_release(release)
    counts = check_apps(release, build, profile, registry, json.loads((ROOT/'apps/launchers.json').read_bytes()))
    result = encode(release) + b'\n'
    write(public, RELEASE, result)
    for path in public.rglob('*'):
        if path.is_file():
            name = path.relative_to(public).as_posix()
            require(name in rows or name == RELEASE, 'Unlisted file ' + name)
    summary = dict(previous=expected, candidate=digest(result), parent=parent, components=pins,
                   devicePrevious=device.name, deviceCandidate=digest(device_catalog), preview=preview,
                   counts=counts, bundles=bundles, marker=prior['id'], deviceMarker=device_marker['id'])
    if solidcraft_drafts is not None:
        summary['deviceRuntime'] = step['deviceRuntime']
    if inherited_marker:
        summary['inheritedDeviceMarker'] = inherited_marker
    write(output, 'copies.json', encode(copies))
    write(output, 'summary.json', encode(summary))
    print(json.dumps(summary))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['base', 'device', 'output']:
        parser.add_argument(name, type=Path)
    parser.add_argument('expected')
    parser.add_argument('sources', type=Path, help='Directory of independent app and craft-libs checkouts')
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--only', choices=APPS, action='append', help='Refresh only these editors. All other pins must match the installed viewer.')
    parser.add_argument('--solidcraft-drafts', type=Path, help='Verified old and new QCodex bundles from build_solidcraft_drafts.mjs')
    parser.add_argument('--prism-guide', type=Path, help='Update the Prism instructions in QCodex without changing engines or tools')
    parser.add_argument('--motor-results', type=Path, help='Refresh the QCodex motor results display and guidance')
    parser.add_argument('--solidcraft-account', type=Path, help='Paired QCodex entries from build_cadcraft_pdf.mjs')
    parser.add_argument('--cadcraft-pdf', type=Path, help='Verified browser entries from build_cadcraft_pdf.mjs')
    parser.add_argument('--device-marker-catalog', type=Path,
                        help='Previous viewer overlay’s device apps.json for a retained disabled-cache marker')
    assemble(**vars(parser.parse_args()))
