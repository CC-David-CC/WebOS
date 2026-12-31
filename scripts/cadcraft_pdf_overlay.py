"""Check both sides of the browser PDF workflow before assembling the two entries."""
import json

from component_sources import read_pins, verify_checkout
from package_craft_engine import digest, git, info

QCODEX = 'apps/qcodex'
CHANGED = {
    'cadcraft': {'assembly/viewer/cadcraft-live.mjs'},
    'qcodex': {'apps/qcodex/desktop.mjs', 'apps/qcodex/cadcraft-tools.json', 'apps/qcodex/cadcraft-mcp.mjs'},
}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def validate_target(only, solidcraft_drafts):
    require(only and sorted(only) in (['cadcraft'], ['cadcraft', 'texturecraft']) and solidcraft_drafts is None,
            'Use --cadcraft-pdf with --only cadcraft and optionally --only texturecraft')


def entries(root, sources, pair, inputs, catalog):
    changes, scripts = {}, {}
    for app, expected in CHANGED.items():
        previous = pair / 'previous' / app
        proposed = pair / 'proposed' / app
        old = json.loads((previous / 'inputs.json').read_bytes())
        new = json.loads((proposed / 'inputs.json').read_bytes())
        require(old.keys() == new.keys() and all(inputs.get(key) == value for key, value in old.items()),
                'Browser inputs differ from the installed ' + app)
        require({key for key in new if new[key] != old[key]} == expected,
                'Unexpected browser edits for ' + app)
        for key in sorted(expected):
            source = sources / key.removeprefix('apps/') if key.startswith('apps/') else root / key
            require(digest(source.read_bytes()) == new[key], 'Bundle built with different source ' + key)
            changes[key] = new[key]
        files = catalog[app]['files']
        for entry in (['index.mjs', 'index.css'] if app == 'qcodex' else ['index.mjs']):
            require(info((previous / entry).read_bytes()) == files[entry],
                    'Could not reproduce previous ' + app + '/' + entry)
        if app == 'qcodex':
            require((previous / 'index.css').read_bytes() == (proposed / 'index.css').read_bytes(),
                    'QCodex style changed')
        script = (proposed / 'index.mjs').read_bytes()
        require(script and info(script) != files['index.mjs'], 'Missing updated ' + app + ' browser entry')
        scripts[app] = script
    return changes, scripts


def prepare(root, sources, pair, release, inputs, desktop_apps, device_apps, preview):
    for app in CHANGED:
        require(desktop_apps[app] == device_apps[app], 'Device overrides ' + app)
    selected = read_pins(root)[QCODEX]
    previous = release['lockedSources'][QCODEX]
    require(previous['commit'] == release['components'][QCODEX] and
            release['sourceObjectFormats'][QCODEX] == selected['objectFormat'] and
            dict(previous, commit=selected['commit']) == selected, 'QCodex repository changed')
    if not preview:
        verify_checkout(sources / 'qcodex', selected)
        require(not git(sources / 'qcodex', 'status', '--porcelain', '--untracked-files=no'),
                'Uncommitted QCodex source')
    changes, scripts = entries(root, sources, pair, inputs, desktop_apps)
    release['lockedSources'][QCODEX] = selected
    return {QCODEX: selected['commit']}, changes, scripts
