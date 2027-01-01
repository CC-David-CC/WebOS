"""Package a WebOS browser engine against verified support files in a viewer.

Give this the previous viewer inventory, an unchanged base, a clean app checkout,
and the web-target wasm-bindgen output. The staging tree contains only changes.
The copy map identifies unchanged assets for new versioned directories.
"""
import argparse
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

APPS = ('photocraft vectorcraft filmcraft lightcraft pdfcraft effectcraft anicraft '
        'designcraft figcraft texturecraft materialcraft soundcraft wordcraft '
        'deckcraft cadcraft gridcraft solidcraft').split()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def integrity(data):
    return 'sha384-' + base64.b64encode(hashlib.sha384(data).digest()).decode()


def info(data):
    return dict(bytes=len(data), sha256=digest(data))


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def write(root, name, data):
    if not name or '..' in name or name.startswith('/') or '\\' in name:
        raise ValueError(name)
    dest = root / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)


def git(root, *args):
    return subprocess.check_output(['git', '-C', root, *args]).decode().strip()


FONT_COMMITS = {
    'anicraft': 'b076417b5880bd4154bd22f00695b1d28c6bea83',
    'materialcraft': 'c1db6d1a8ed772191241c3d185e2104be84d8691',
    'figcraft': '24784f1552471dad877558495d2f3acfc50430c5',
}
DEFAULT_FONTS = 'e5f6cc5577fab9534095a6dfe2d409b2d9f72b1d'


def resources(app, source):
    """Use the WebOS font pin where specified, otherwise the deployed fonts."""
    if app == 'solidcraft':
        # SolidCraft's font files and their notices are in the application git tree.
        return {}
    font_pin = source / 'webos/craft-fonts.rev'
    fonts = font_pin.read_text().strip() if font_pin.exists() else FONT_COMMITS.get(app, DEFAULT_FONTS)
    pins = {'CRAFT_FONTS_DIR': fonts}
    translation_pin = source / 'craft-i18n.rev'
    if translation_pin.exists():
        pins['CRAFT_I18N_DIR'] = translation_pin.read_text().strip()
    result = {}
    for variable, revision in pins.items():
        root = Path(os.environ[variable])
        if not root.is_absolute() or not re.fullmatch('[0-9a-f]{40}', revision):
            raise ValueError('Invalid resource ' + variable)
        if git(root, 'rev-parse', 'HEAD') != revision or git(root, 'status', '--porcelain'):
            raise ValueError('Check ' + variable + ' at ' + revision)
        result[variable] = (root, revision)
    return result


def notices(inputs):
    files = {}
    for variable, (root, revision) in inputs.items():
        group = 'fonts' if variable == 'CRAFT_FONTS_DIR' else 'i18n'
        paths = [Path(name) for name in ('LICENSE-APACHE', 'LICENSE-MIT', 'ATTRIBUTION.md')]
        if group == 'fonts':
            # Newer releases list their Latin interface faces separately.
            lines = (root / 'fonts/manifest.txt').read_text().splitlines()
            latin = root / 'fonts/latin-manifest.txt'
            if latin.exists():
                if latin.is_symlink() or not latin.resolve().is_relative_to(root.resolve()):
                    raise ValueError('Invalid Latin font manifest')
                lines.extend(latin.read_text().splitlines())
            for line in lines:
                if not line.strip() or line.startswith('#'):
                    continue
                fields = [field.strip() for field in line.split('|')]
                face = root / fields[2]
                if not face.resolve().is_relative_to(root.resolve()) or digest(face.read_bytes()) != fields[6]:
                    raise ValueError('Font manifest mismatch')
                paths.append(Path(fields[5]))
        for path in set(paths):
            item = root / path
            if not item.resolve().is_relative_to(root.resolve()) or item.is_symlink() or not item.is_file():
                raise ValueError('Missing notice ' + str(path))
            files[f'notices/{group}/{revision}/{path.as_posix()}'] = item.read_bytes()
    return files


def registry(data):
    entries = json.loads(data)
    if not isinstance(entries, list) or not entries or len({t['name'] for t in entries}) != len(entries):
        raise ValueError('Invalid tool registry')
    return data


def linked_commands(stable, generated):
    """The existing relay pins the unversioned tool list by digest."""
    def by_name(data):
        return {tool['name']: tool['inputSchema'] for tool in json.loads(registry(data))}

    before = by_name(stable)
    after = by_name(generated)
    for name, schema in before.items():
        if name not in after:
            raise ValueError('Removed linked command ' + name)
        current = after[name]
        if (set(current.get('required', [])) - set(schema.get('required', [])) or
                set(schema.get('properties', {})) - set(current.get('properties', {}))):
            raise ValueError('Review linked command arguments ' + name)
    return dict(signedSHA256=digest(stable), generatedSHA256=digest(generated),
                signedCount=len(before), generatedCount=len(after))


def public_wasm(data, checkout):
    """Remap build paths in the data section without shifting a single offset."""
    if data[:8] != b'\0asm\x01\x00\x00\x00':
        raise ValueError('Bad wasm version')
    paths = {checkout.resolve().parent: 'sources', Path.home(): 'user'}
    for variable in ('RUSTUP_HOME', 'CARGO_HOME', 'CRAFT_FONTS_DIR', 'CRAFT_I18N_DIR'):
        if os.environ.get(variable):
            paths[Path(os.environ[variable]).resolve()] = variable.split('_')[0].lower()
    pos = 8
    while pos < len(data):
        section = data[pos]
        pos += 1
        length = 0
        for shift in range(0, 35, 7):
            byte = data[pos]
            pos += 1
            length |= (byte & 127) << shift
            if byte < 128:
                break
        else:
            raise ValueError('Invalid WebAssembly section length')
        end = pos + length
        if end > len(data):
            raise ValueError('Truncated WebAssembly section')
        if section == 11:
            segment = data[pos:end]
            for path in sorted(paths, key=lambda p: -len(str(p))):
                before = os.fsencode(path) + b'/'
                if before not in segment:
                    continue
                stem = ('/webos/' + paths[path]).encode()
                if len(stem) >= len(before):
                    raise ValueError('Use rustc path remapping for short build paths')
                after = stem.ljust(len(before) - 1, b'_') + b'/'
                segment = segment.replace(before, after)
            if len(segment) != length:
                raise ValueError('Unexpected layout change')
            data = data[:pos] + segment + data[end:]
        pos = end
    if any(os.fsencode(path) + b'/' in data for path in paths):
        raise ValueError('Unmapped path outside the data section')
    return data


def compressed(cache, data):
    key = digest(data) + '.gz'
    if not (cache / key).exists():
        write(cache, key, gzip.compress(data, compresslevel=6, mtime=0))
    packed = (cache / key).read_bytes()
    if digest(gzip.decompress(packed)) != digest(data):
        raise ValueError('Invalid cached engine')
    return packed


def solidcraft_bindings(js, wasm):
    """Supply rquickjs 0.15's host clock in the page and its module workers."""
    # wasm-bindgen emits a bare module specifier for QuickJS's C shim.
    # Browsers cannot resolve it. The shim expects Unix microseconds as f64.
    pattern = r"""^import \* as (\w+) from ["']env["'];?[ \t]*$"""

    def clock(match):
        return ('const ' + match.group(1) +
                ' = { __rquickjs_host_now_us: () => Date.now() * 1000 };')

    bindings, count = re.subn(pattern, clock, js, flags=re.MULTILINE)
    if count != 1 or b'__rquickjs_host_now_us' not in wasm:
        raise ValueError('Review the SolidCraft QuickJS host imports')
    return bindings


def solidcraft_assets(source):
    """Package the resources referenced by the SolidCraft account frame and its workers."""
    web = source / 'apps/solidcraft-web'
    files = {}
    for name in ['ATTRIBUTION.md', 'THIRD-PARTY-LICENSES.txt', 'LICENSE-BRAND', 'NOTICE', 'LICENSE-MIT', 'LICENSE-APACHE']:
        files[name] = (source / name).read_bytes()
    for name in ['compute-worker.js', 'fillet-worker.mjs', 'channel-storage.txt']:
        files[name] = (web / name).read_bytes()
    # Keep the verified WebOS startup page and loading artwork. Trunk's normal
    # manifest, service worker and install flow are for the standalone editor.
    for path, folder in re.findall(r'<link data-trunk rel="copy-file" href="([^"]+)" data-target-path="([^"]+)"', (web / 'index.html').read_text()):
        item = web / path
        if not item.resolve().is_relative_to((source / 'assets').resolve()) or item.is_symlink():
            raise ValueError('Invalid SolidCraft resource')
        key = folder + '/' + item.name
        if key in files or not key.startswith(('fonts/', 'icons/')):
            raise ValueError('Invalid SolidCraft destination ' + key)
        files[key] = item.read_bytes()
    return files


def package(app, source, sites, previous, base, output, preview=False):
    release = json.loads(previous.read_bytes())
    key = 'engine' if app == 'wordcraft' else app + 'Engine'
    old = release[key]
    rows = {r['path']: r for r in release['files']}
    prefix = old.get('directory', app).rstrip('/') + '/'
    if not re.fullmatch(app + r'/(?:[a-f0-9]{64}/)?', prefix):
        raise ValueError(prefix)

    def read(name):
        path = prefix + name
        data = (base / path).read_bytes()
        if rows[path] != dict(path=path, **info(data)):
            raise ValueError(path)
        return data

    def command(*args):
        return git(source, *args)

    commit = command('rev-parse', 'HEAD')
    if not preview:
        if command('status', '--porcelain', '--untracked-files=no'):
            raise ValueError('Uncommitted source in ' + app)
        command('merge-base', '--is-ancestor', old['sourceCommit'], commit)
    before = read('component-build.json')
    if digest(before) != old['receiptSHA256']:
        raise ValueError('Invalid base receipt')
    inputs = resources(app, source)
    payload, retained = notices(inputs), {}
    for item in json.loads(before)['files']:
        name = item['path']
        if (name in ('.htaccess', 'index.html', 'wasm-transport.json') or
                name.startswith(('snippets/', 'app/', 'pdfcraft-ocr-worker-', 'vectorcraft-plugin-worker')) or
                name.endswith(('.wasm', '.wasm.bin', '.mjs')) or
                re.fullmatch(app + r'(?:[-_]web(?:-[\w-]+)?)?\.js', name)):
            continue
        if rows[prefix + name] != dict(item, path=prefix + name):
            raise ValueError('Changed asset ' + name)
        retained[name] = dict(bytes=item['bytes'], sha256=item['sha256'])
    # Ship refreshed notices and any changed browser worker implementations.
    for name in list(retained):
        if name.removeprefix('notices/') in ('NOTICE', 'LICENSE-APACHE', 'LICENSE-MIT', 'ATTRIBUTION.md'):
            candidate = source / name.removeprefix('notices/')
            if candidate.is_file() and not candidate.is_symlink():
                payload[name] = candidate.read_bytes()
    for name in ['audio-worklet.js', 'worker.js', 'fatal-recovery.js', 'audio-startup.js']:
        for part in ['web', '']:
            candidate = source / 'apps' / (app + '-web') / part / name
            if candidate.is_file():
                payload[name] = candidate.read_bytes()
                break
    if app == 'solidcraft':
        payload.update(solidcraft_assets(source))
        if any(n.startswith(('fonts/', 'icons/')) and n not in payload for n in retained):
            raise ValueError('SolidCraft asset layout changed')
    html = read('index.html').decode()
    script, = re.findall(r'<script[^>]*src="\./([^"]+\.mjs)"', html)
    boot = read(script).decode()
    # Replace all generated preload entries. Old immutable assets remain in
    # the prior directory so open windows can finish their work.
    html = re.sub(r'<link\b(?=[^>]*\brel="(?:modulepreload|preload)")(?=[^>]*\bhref="[^"]+\.(?:js|wasm|wasm\.bin)")[^>]*>', '', html)
    site = sites / app
    commands = None
    if 'mcp-tools.json' in retained:
        current_tools = (site / 'mcp-tools.json').read_bytes()
        stable_path = app + '/mcp-tools.json'
        stable = (base / stable_path).read_bytes()
        if rows[stable_path] != dict(path=stable_path, **info(stable)):
            raise ValueError('Wrong signed catalog ' + app)
        commands = linked_commands(stable, current_tools)
        # Versioned packages carry their own registry. The relay and QCodex
        # continue to read the unversioned URL with the deployed signature.
        if 'directory' in old:
            # The new native server also advertises desktop-only arguments.
            # The account frame still enforces the signed eight-tool interface.
            if app == 'solidcraft' and commands['signedCount'] != 8:
                raise ValueError('Review SolidCraft account tools')
            payload['mcp-tools.json'] = stable if app == 'solidcraft' else current_tools
    js = (site / 'engine.js').read_text()
    raw = public_wasm((site / 'engine_bg.wasm').read_bytes(), source)
    if not raw.startswith(b'\x00asm') or 'engine_bg.wasm' not in js:
        raise ValueError('Invalid bindgen output for ' + app)
    if app == 'solidcraft':
        js = solidcraft_bindings(js, raw)
    short = digest(raw)[:16]
    for path in sorted((site / 'snippets').rglob('*')):
        if path.is_file():
            name = path.relative_to(site).as_posix()
            data = path.read_bytes()
            if prefix + name in rows and digest(data) != rows[prefix + name]['sha256']:
                updated = 'snippets/' + short + '/' + name.removeprefix('snippets/')
                js = js.replace('./' + name, './' + updated)
                name = updated
            payload[name] = data
    separate = app in ('filmcraft', 'lightcraft', 'effectcraft', 'solidcraft')
    if separate:
        # These apps pass a compiled module to workers or supply a bespoke
        # startup callback. Both the page and its workers need the same glue.
        wasm = raw
        wasm_name = f'{app}-{short}.wasm'
        if app == 'solidcraft':
            wasm_name = f'solidcraft-web-{short}_bg.wasm'

    else:
        wasm = compressed(sites / 'compressed', raw)
        wasm_name = f'{app}-{short}.wasm.bin'
    js = js.replace("new URL('engine_bg.wasm', import.meta.url)", "new URL('" + wasm_name + "', import.meta.url)")
    js_name = f'{app}-{digest(js.encode())[:16]}.js'
    if app == 'solidcraft':
        # The Forms worker accepts files in the current versioned folder
        # matching the application's own Trunk naming scheme.
        js_name = f'solidcraft-web-{digest(js.encode())[:16]}.js'
        if 'solidcraft_web.js' not in boot or 'solidcraft_web_bg.wasm' not in boot:
            boot = re.sub(r'solidcraft-web-[0-9a-f]+\.js', 'solidcraft_web.js', boot)
            boot = re.sub(r'solidcraft-web-[0-9a-f]+_bg\.wasm', 'solidcraft_web_bg.wasm', boot)
        if boot.count('solidcraft_web.js') != 1 or boot.count('solidcraft_web_bg.wasm') != 1:
            raise ValueError('Unexpected SolidCraft boot module')
    payload[js_name] = js.encode()
    payload[wasm_name] = wasm
    if separate:
        def paths(text):
            return text.replace(app + '_web.js', js_name).replace(app + '_web_bg.wasm', wasm_name)
        boot = paths(boot)
        if 'worker.js' in payload:
            payload['worker.js'] = paths(payload['worker.js'].decode()).encode()
        if app == 'filmcraft':
            boot = re.sub(r'const build = "[0-9a-f]{16}"', f'const build = "{short}"', boot)
    else:
        boot = f"""import init, * as bindings from './{js_name}';
const response = await fetch('./{wasm_name}', {{integrity: '{integrity(wasm)}'}});
if (!response.ok || !response.body) throw Error('Failed to load {app} engine');
const stream = response.body.pipeThrough(new DecompressionStream('gzip'));
const module_or_path = new Response(stream, {{headers: {{'Content-Type': 'application/wasm'}}}});
const wasm = await init({{module_or_path}});
window.wasmBindings = bindings;
dispatchEvent(new CustomEvent('TrunkApplicationStarted', {{detail: {{wasm}}}}));
"""
    if app == 'pdfcraft':
        for name in ['ocr.js', 'ocr_bg.wasm']:
            payload[name] = (sites / 'ocr' / name).read_bytes()
        payload['ocr_loader.js'] = b"import init from './ocr.js';await init();\n"
        html = re.sub(r'pdfcraft-ocr-worker-[0-9a-f]+_loader.js', 'ocr_loader.js', html)
    if app == 'vectorcraft':
        # Interface faces have a separate load queue. There are no additional document fonts.
        payload['fonts/manifest.txt'] = b'# No additional document fonts configured.\n'
        for name in ['vectorcraft-plugin-worker.js', 'vectorcraft-plugin-worker_bg.wasm']:
            payload[name] = (sites / 'vworker' / name).read_bytes()
        payload['vectorcraft-plugin-worker_loader.js'] = read('vectorcraft-plugin-worker_loader.js')
    for name in list(payload):
        if name.endswith('.wasm') and name != wasm_name:
            payload[name] = public_wasm(payload[name], source)
        if os.fsencode(Path.home()) + b'/' in payload[name]:
            raise ValueError('Local path in ' + name)
    loader = 'webos-boot-' + digest(boot.encode())[:16] + '.mjs'
    payload[loader] = boot.encode()
    preload = f'<link rel="modulepreload" href="./{js_name}" crossorigin="anonymous" integrity="{integrity(js.encode())}">'
    if app == 'solidcraft':
        preload += f'\n<link rel="solidcraft-wasm" href="./{wasm_name}">'
    html = html.replace('./' + script, './' + loader).replace('</head>', preload + '\n</head>')
    payload['index.html'] = html.encode()
    inventory = retained | {name: info(data) for name, data in payload.items()}
    receipt = dict(schema='webos-component-build/1', component=app, sourceCommit=commit,
                   sourceTree=command('rev-parse', 'HEAD^{tree}'), profile='release',
                   cargoLockSHA256=digest((source / 'Cargo.lock').read_bytes()),
                   buildInputs={k: v[1] for k, v in inputs.items()},
                   baseReceiptSHA256=digest(before), appWasmSHA256=digest(raw),
                   transport='identity' if separate else 'gzip-stream',
                   files=[dict(path=k, **v) for k, v in sorted(inventory.items())],
                   totalBytes=sum(v['bytes'] for v in inventory.values()))
    if app == 'solidcraft':
        receipt['buildToolchain'] = '1.100.1'
        receipt['features'] = ['profile', 'mesh-convert', 'cadir', 'solidcore']
    if commands:
        receipt['linkedCommands'] = commands
    if preview:
        receipt['preview'] = True
    encoded = encode(receipt) + b'\n'
    entry = dict(sourceCommit=commit, bytes=receipt['totalBytes'], receiptSHA256=digest(encoded))
    if 'sourceTree' in old:
        entry['sourceTree'] = receipt['sourceTree']
    if 'directory' in old:
        entry['directory'] = app + '/' + digest(encoded)
    folder = entry.get('directory', app) + '/'
    copies = {}
    for name, details in inventory.items():
        target = folder + name
        if rows.get(target) == dict(path=target, **details):
            continue
        if name in payload:
            write(output / 'public', target, payload[name])
        else:
            copies[target] = prefix + name
    write(output / 'public', folder + 'component-build.json', encoded)
    result = dict(key=key, previous=old, current=entry, copies=copies, preview=preview)
    write(output / 'engines', app + '.json', encode(result))
    print(app, folder, receipt['totalBytes'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app', choices=APPS)
    for field in ['source', 'sites', 'previous', 'base', 'output']:
        parser.add_argument(field, type=Path)
    parser.add_argument('--preview', action='store_true')
    package(**vars(parser.parse_args()))
