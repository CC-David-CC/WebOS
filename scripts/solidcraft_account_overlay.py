"""Pair the SolidCraft account engine with its verified QCodex entry and warning panel."""
import json
import re

from component_sources import read_pins, verify_checkout
from package_craft_engine import digest, git, info, registry

QCODEX = 'apps/qcodex'
CATALOG = 'solidcraft/mcp-tools.json'
UPDATED = {QCODEX + '/' + name for name in (
    'app-connector.mjs', 'app-mcp.mjs', 'desktop.mjs', 'history.mjs', 'index.mjs',
    'resume.mjs', 'solidcraft-mcp.mjs', 'style.css',
)}
ADDED = {QCODEX + '/' + name for name in ('solidcraft-prism.mjs', 'tool-warnings.mjs')}
GUIDE_INPUTS = {QCODEX + '/solidcraft-prism.mjs', QCODEX + '/desktop.mjs'}
ENERGY_INPUTS = {QCODEX + '/' + name for name in ('solidcraft-mcp.mjs', 'tool-warnings.mjs', 'desktop.mjs')}
TOOLS = {'execute', 'inspect_design', 'measure', 'undo', 'redo', 'new_design', 'open', 'save'}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def validate_target(only, drafts, pdf):
    require(only == ['solidcraft'] and drafts is None and pdf is None,
            'Use --solidcraft-account with --only solidcraft in a separate build')


def entries(sources, pair, inputs, catalog, signed, *, guide_only=False, motor_results=False):
    require(not (guide_only and motor_results), 'Only one QCodex change is allowed')
    previous, proposed = pair / 'previous', pair / 'proposed'
    # The paired compiler also builds the PDF entry. Reproduce that entry but
    # keep the installed application and its launcher completely unchanged.
    for key in ('inputs.json', 'index.mjs'):
        before = (previous / 'cadcraft' / key).read_bytes()
        require(before == (proposed / 'cadcraft' / key).read_bytes(), 'Unrelated CADCraft change')
        if key == 'index.mjs':
            require(info(before) == catalog['cadcraft']['files'][key], 'Wrong CADCraft baseline')
        else:
            require(all(inputs.get(k) == v for k, v in json.loads(before).items()), 'CADCraft source mismatch')
    old = json.loads((previous / 'qcodex/inputs.json').read_bytes())
    new = json.loads((proposed / 'qcodex/inputs.json').read_bytes())
    require(all(inputs.get(k) == v for k, v in old.items()), 'Installed browser inputs changed')
    if guide_only or motor_results:
        added, updated = set(), GUIDE_INPUTS if guide_only else ENERGY_INPUTS
    else:
        added, updated = ADDED, UPDATED
    require(new.keys() - old.keys() == added and not old.keys() - new.keys()
            and not added.intersection(inputs), 'Unexpected browser input set')
    require({k for k in old if old[k] != new[k]} == updated, 'Unexpected QCodex edits')
    changes = {}
    for path in sorted(updated | added):
        source = sources / path.removeprefix('apps/')
        require(digest(source.read_bytes()) == new[path], 'Stale QCodex source ' + path)
        changes[path] = new[path]
    # The CLI has extra desktop options. Signing a new account interface is a
    # separate operation. A mismatch silently removes the provider at runtime.
    require({v['name'] for v in json.loads(registry(signed))} == TOOLS, 'Unexpected account tools')
    adapter = (sources / 'qcodex/solidcraft-mcp.mjs').read_text(encoding='utf-8')
    require(re.findall(r"^const catalogHash='([a-f0-9]{64})';$", adapter, re.MULTILINE) == [digest(signed)]
            and "new URL('solidcraft/mcp-tools.json',document.baseURI)" in adapter,
            'QCodex must use the installed SolidCraft account catalog')
    files = catalog['qcodex']['files']
    outputs = {}
    for key in ('index.mjs', 'index.css'):
        require(info((previous / 'qcodex' / key).read_bytes()) == files[key], 'Wrong QCodex baseline ' + key)
        blob = (proposed / 'qcodex' / key).read_bytes()
        if (guide_only or motor_results) and key == 'index.css':
            require(info(blob) == files[key], 'This update cannot change the QCodex stylesheet')
        else:
            require(blob and info(blob) != files[key], 'Missing updated QCodex ' + key)
        outputs[key] = blob
    require(digest(signed).encode() in outputs['index.mjs'], 'Compiled catalog reference missing')
    return changes, outputs


def prepare(root, sources, pair, release, inputs, desktop_apps, device_apps, signed, preview, *,
            guide_only=False, motor_results=False):
    require(desktop_apps['qcodex'] == device_apps['qcodex'], 'Device overrides QCodex')
    compiler = 'scripts/build_cadcraft_pdf.mjs'
    require(inputs.get(compiler) == digest((root / compiler).read_bytes()),
            'Browser compiler does not match the installed CADCraft release')
    selected = read_pins(root)[QCODEX]
    previous = release['lockedSources'][QCODEX]
    require(previous['commit'] == release['components'][QCODEX]
            and release['sourceObjectFormats'][QCODEX] == selected['objectFormat']
            and dict(previous, commit=selected['commit']) == selected, 'QCodex source repository changed')
    if not preview:
        verify_checkout(sources / 'qcodex', selected)
        require(not git(sources / 'qcodex', 'status', '--porcelain', '--untracked-files=no'),
                'Uncommitted QCodex source')
    changes, outputs = entries(sources, pair, inputs, desktop_apps, signed,
                               guide_only=guide_only, motor_results=motor_results)
    release['lockedSources'][QCODEX] = selected
    return {QCODEX: selected['commit']}, changes, outputs
