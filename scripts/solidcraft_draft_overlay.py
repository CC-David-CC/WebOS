"""Validate the coupled SolidCraft, browser QCodex and desktop source changes."""
import difflib
import json
import subprocess

from assemble_public_safety import retain_menu
from component_sources import read_pins, verify_checkout
from package_craft_engine import digest, encode, git

QCODEX = 'apps/qcodex'
DESKTOP = 'platform/desktop'
EDITOR = 'apps/solidcraft/webos/chat-editor.mjs'
BRIDGE = ('apps/qcodex/desktop.mjs', 'apps/qcodex/solidcraft-mcp.mjs', EDITOR)
SHELL = ('app.js', 'desktop-apps.js')


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def marker_source(bootstrap, profile, active, marker, previous_step, earlier=None):
    """Check a device marker even after a separate device-only bundle update.

    A disabled cache can retain the previous marker. Its exact input must be
    the catalog pinned by the last verified viewer overlay. Never use that
    catalog as the starting point for the new device edition.
    """
    if earlier is None:
        require(marker['id'] == digest(bootstrap + profile + active), 'Invalid device edition')
        return None
    require(marker['version'] == 'webos-viewer-cache-disabled/1', 'Active cache marker mismatch')
    require(marker['release'] == previous_step['parentCommit'], 'Wrong device marker release')
    require(digest(earlier) == previous_step['deviceCatalogSHA256'], 'Unpinned marker catalog')
    require(marker['id'] == digest(bootstrap + profile + earlier), 'Unverified old device marker')
    old, now = json.loads(earlier), json.loads(active)
    require(now == {**old, 'apps': now['apps']}, 'Unexpected device registry changes')
    ids = [entry['id'] for entry in old['apps']]
    require(len(set(ids)) == len(ids) and ids == [entry['id'] for entry in now['apps']],
            'Changed device launcher list')
    retained = {}
    for before, after in zip(old['apps'], now['apps']):
        if before == after:
            continue
        app = before['id']
        require(app not in ('solidcraft', 'qcodex'), 'Target bundle was independently updated')
        require(after['kind'] == 'browser', 'Unexpected device launcher type')
        files = after['files']
        bundle = digest(encode(files))
        path = f'assets/desktop/apps/{app}/{bundle}/index.mjs'
        require(after == {**before, 'files': files, 'path': path, 'bundleSHA256': bundle,
                          'sha256': files['index.mjs']['sha256'], 'bytes': files['index.mjs']['bytes']},
                'Unverified device bundle ' + app)
        require(bundle != before['bundleSHA256'], 'Unchanged device bundle ' + app)
        retained[app] = bundle
    require(retained, 'Unnecessary marker catalog')
    return dict(catalogSHA256=digest(earlier), markerId=marker['id'], retainedBundles=retained)


def transplant(original, edited, destination):
    """Apply disjoint, context-checked changes. Reject ambiguous or overlapping edits."""
    a = original.splitlines(keepends=True)
    b = edited.splitlines(keepends=True)
    groups = difflib.SequenceMatcher(None, a, b, autojunk=False).get_grouped_opcodes(4)
    chunks = []
    cursor = 0
    for group in groups:
        start, end = group[0], group[-1]
        before = b''.join(a[start[1]:end[2]])
        after = b''.join(b[start[3]:end[4]])
        require(before and destination.count(before) == 1, 'Device desktop needs a manual merge')
        pos = destination.index(before)
        require(pos >= cursor, 'Device desktop changes overlap')
        chunks.extend((destination[cursor:pos], after))
        cursor = pos + len(before)
    return b''.join([*chunks, destination[cursor:]])


def merge_desktop(deployed, proposed, device):
    # Carry only the actual desktop change into the device edition. Also
    # reconstruct the result in the opposite order, including device login.
    result = transplant(deployed, proposed, device)
    require(result == transplant(deployed, device, proposed), 'Incompatible desktop changes')
    require(transplant(proposed, deployed, result) == device, 'Device overlay changed')
    return result


def browser_entry(folder, sources, inputs, entry):
    previous, proposed = folder / 'previous', folder / 'proposed'
    old = json.loads((previous / 'sources.json').read_bytes())
    new = json.loads((proposed / 'sources.json').read_bytes())
    require(old.keys() == new.keys() and all(inputs.get(path) == h for path, h in old.items()),
            'QCodex input set differs from the installed sources')
    require({path for path in new if new[path] != old[path]} == set(BRIDGE),
            'Only the SolidCraft bridge and its QCodex guide may change')
    changed = {}
    for path in BRIDGE:
        sha = digest((sources / path.removeprefix('apps/')).read_bytes())
        require(sha == new[path], 'Bundle built with different source ' + path)
        changed[path] = sha
    for name in ('index.mjs', 'index.css'):
        require(digest((previous / name).read_bytes()) == entry['files'][name]['sha256'],
                'Previous entry is not reproducible ' + name)
    require((proposed / 'index.css').read_bytes() == (previous / 'index.css').read_bytes(),
            'QCodex style changed')
    compiled = (proposed / 'index.mjs').read_bytes()
    require(compiled and digest(compiled) != entry['files']['index.mjs']['sha256'],
            'Missing updated QCodex browser entry')
    return changed, compiled


def prepare(root, sources, device, release, inputs, read, preview):
    """Pin the desktop gitlink and the independently locked SHA-256 QCodex repo."""
    selected = read_pins(root)
    desktop = sources / 'desktop'
    installed = release['components']
    pins = {}
    for name, path in [(DESKTOP, desktop), (QCODEX, sources / 'qcodex')]:
        pin = selected[name]
        if not preview:
            verify_checkout(path, pin)
            require(not git(path, 'status', '--porcelain', '--untracked-files=no'),
                    'Uncommitted ' + name)
        require(pin['objectFormat'] == release['sourceObjectFormats'][name],
                'Source object format changed for ' + name)
        pins[name] = pin['commit']
    locked = release['lockedSources'][QCODEX]
    require(locked['commit'] == installed[QCODEX] and
            dict(locked, commit=pins[QCODEX]) == selected[QCODEX],
            'QCodex source repository changed')
    release['lockedSources'][QCODEX] = selected[QCODEX]
    changes, viewer, companion, prior = {}, {}, {}, {}
    for name in SHELL:
        rel = 'active-system/' + name
        path = DESKTOP + '/' + rel
        old = subprocess.check_output(['git', '-C', desktop, 'show', installed[DESKTOP] + ':' + rel])
        data = (desktop / rel).read_bytes()
        require(digest(old) == inputs[path] and old != data, 'Unexpected desktop source ' + path)
        changes[path] = digest(data)
        deployed = read(name)
        if name == 'app.js':
            data = retain_menu(old, deployed, data)
        else:
            require(deployed == old, 'Desktop source differs from viewer ' + name)
        previous = (device / name).read_bytes()
        viewer[name] = data
        companion[name] = merge_desktop(deployed, data, previous)
        prior[name] = digest(previous)
    return pins, changes, viewer, companion, prior
