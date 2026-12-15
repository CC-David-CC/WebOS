#!/usr/bin/env python3
"""Package test-server code without account data or dependency installation."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil
import tarfile
import tempfile

from component_sources import object_format, read_pins, release_provenance, verify_release

ROOT = Path(__file__).resolve().parent.parent
ACCOUNTS_BACKEND = 'c53a2f64b287b1f59bd90cdcd355766c5d713e63'


def git(owner, *args):
    return subprocess.check_output(['git', '--no-optional-locks', '-c', 'core.hooksPath=/dev/null', '-C', str(ROOT / owner), *args])


def cardboard_build_environment():
    # rustc embeds absolute source paths in panic diagnostics. Preserve caller
    # options and remove checkout and dependency-cache names from the adapter.
    env = os.environ.copy()
    flags = env.get('CARGO_ENCODED_RUSTFLAGS')
    options = flags.split('\x1f') if flags else env.get('RUSTFLAGS', '').split()
    cargo = Path(env.get('CARGO_HOME') or Path.home()/'.cargo').resolve()
    target = Path(env.get('CARGO_TARGET_DIR') or ROOT/'apps/cardboard-studio/laser/target').resolve()
    env['CARGO_TARGET_DIR'] = str(target)
    for path, replacement in ((ROOT, '/webos'), (cargo, '/cargo'), (target, '/target')):
        options.append(f'--remap-path-prefix={path}={replacement}')
    env['CARGO_ENCODED_RUSTFLAGS'] = '\x1f'.join(options)
    return env


def pinned_archive(archive, out):
    # An identical pinned tree must produce the same transport bytes, even
    # when built under another directory name or Unix account.
    with archive.open('xb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as zipped:
        with tarfile.open(fileobj=zipped, mode='w') as tar:
            for file in sorted(out.rglob('*')):
                if not file.is_file():
                    continue
                info = tar.gettarinfo(file, arcname=file.relative_to(out).as_posix())
                info.uid = info.gid = info.mtime = 0
                info.uname = info.gname = ''
                with file.open('rb') as data:
                    tar.addfile(info, data)


def package_cardboard(out, pins, versions):
    """Build only the print adapter and its two selected source trees."""
    app, vector = 'apps/cardboard-studio', 'apps/vectorcraft'
    for component, paths in ((app, ['laser']), (vector, [])):
        pin = pins[component]['commit']
        if (git(component, 'rev-parse', 'HEAD').decode().strip() != pin or
                git(component, 'status', '--porcelain', '--untracked-files=all', '--', *paths)):
            raise SystemExit(f'Check out the clean {component} pin before building Illustrator support')
        versions[component] = pin
    core = out / 'app'
    core.mkdir(parents=True)
    for module in ('__init__', 'model', 'pieces', 'labels', 'placement_guide', 'plans', 'examples', 'studies', 'thumbnail', 'fabrication', 'bundle'):
        source = 'app/' + module + '.py'
        (core / (module + '.py')).write_bytes(git(app, 'show', versions[app] + ':' + source))
    for name in git(vector, 'ls-tree', '-r', '--name-only', versions[vector], '--',
                    'LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'licenses').decode().splitlines():
        target = out / 'vectorcraft' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git(vector, 'show', versions[vector] + ':' + name))
    # Cargo hashes absolute paths into crate metadata for local dependencies
    # outside the package root. rustc's path remapping only fixes diagnostics.
    # Give both clean checkouts the same relative paths. Keep the sources and
    # lockfile pinned and rebase only the sibling library paths in a scratch manifest.
    env = cardboard_build_environment()
    target = Path(env['CARGO_TARGET_DIR'])
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='cardboard-', dir=target) as directory:
        stage = Path(directory)
        (stage / 'src').symlink_to(ROOT / app / 'laser' / 'src', target_is_directory=True)
        (stage / 'vectorcraft').symlink_to(ROOT / vector, target_is_directory=True)
        manifest = git(app, 'show', versions[app] + ':laser/Cargo.toml')
        (stage / 'Cargo.toml').write_bytes(manifest.replace(b'"../../vectorcraft/', b'"vectorcraft/'))
        (stage / 'Cargo.lock').write_bytes(git(app, 'show', versions[app] + ':laser/Cargo.lock'))
        build = subprocess.run(['cargo', 'build', '--release', '--locked', '--message-format=json-render-diagnostics'],
                               cwd=stage, stdout=subprocess.PIPE, text=True, check=True, env=env)
    artifacts = [json.loads(line) for line in build.stdout.splitlines()]
    binary, = (entry['executable'] for entry in artifacts if entry.get('executable')
               and entry['target']['name'] == 'cardboard-ai')
    shutil.copyfile(binary, out / 'cardboard-ai')
    (out / 'cardboard-ai').chmod(0o700)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--archive', required=True, type=Path)
    packaging = parser.add_mutually_exclusive_group()
    packaging.add_argument('--guest-network-base', type=Path,
                        help='Retain backend package versions from this release receipt and add the pinned guest modules')
    packaging.add_argument('--retained-backend', type=Path,
                           help='Retain verified packages and guest runtime from this installed backend directory')
    packaging.add_argument('--pinned-components', action='store_true',
                           help='Build the platform packages, guest worker and database migrations from the parent source pins')
    args = parser.parse_args()
    retained = None
    if args.guest_network_base:
        retained = json.loads(args.guest_network_base.read_bytes())
        if retained['schema'] != 'webos-viewer-backend/1' or set(retained['components']) != {
                'platform/accounts', 'platform/runtime', 'platform/storage'}:
            raise ValueError('Expected a viewer backend release with the three retained platform packages')
    out, archive = args.output.absolute(), args.archive.absolute()
    assert not out.exists() and not archive.exists() and not out.is_relative_to(ROOT)
    assert not archive.is_relative_to(out)
    out.mkdir(mode=0o700)
    versions = {}
    running = None
    if args.retained_backend:
        source = args.retained_backend.resolve(strict=True)
        running = json.loads((source / 'backend-release.json').read_bytes())
        if running['schema'] != 'webos-viewer-backend/1' or (running['concurrentTransfers'], running['sharedConcurrentTransfers']) != (8, 16):
            raise ValueError('Expected the retained viewer backend with the current transfer limits')
        versions = {key: running['components'][key] for key in
                    ('platform/accounts', 'platform/runtime', 'platform/storage')}
        for record in running['files']:
            name = record['path']
            if not (name.startswith('packages/') or name == 'serve-viewer-wire.py'):
                continue
            if name.startswith('packages/webos_ledger/') or name == 'packages/webos_accounts/credit_lifetime.py':
                continue
            relative = Path(name)
            if relative.is_absolute() or '..' in relative.parts or relative.as_posix() != name:
                raise ValueError(f'Invalid retained package path: {name}')
            path = source / relative
            data = path.read_bytes()
            if not path.resolve().is_relative_to(source) or len(data) != record['bytes'] or hashlib.sha256(data).hexdigest() != record['sha256']:
                raise ValueError(f'Retained package bytes differ: {name}')
            target = out / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(data)
    if retained or running:
        verify_release(retained or running)
    pins = read_pins(ROOT)
    for name in (() if running else ('accounts', 'runtime', 'storage')):
        owner = 'platform/' + name
        commit = ACCOUNTS_BACKEND if name == 'accounts' else git(owner, 'rev-parse', 'HEAD').decode().strip()
        if args.pinned_components:
            commit = pins[owner]['commit']
        if retained:
            commit = retained['components'][owner]
            if object_format(commit) != git(owner, 'rev-parse', '--show-object-format=storage').decode().strip():
                raise ValueError(f'Retained component object format differs from {owner}')
        versions[owner] = commit
        prefix = 'src/webos_' + name + '/'
        files = git(owner, 'ls-tree', '-r', '--name-only', commit, '--', prefix).decode().splitlines()
        for source in files:
            if Path(source).suffix not in ('.py', '.json', '.mjs', '.txt'):
                continue
            relative = Path('packages') / ('webos_' + name) / source[len(prefix):]
            target = out / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git(owner, 'show', commit + ':' + source))
    extensions = {}
    if retained:
        old = {r['path']: r for r in retained['files'] if r['path'].startswith('packages/')}
        actual = {p.relative_to(out).as_posix(): p for p in (out / 'packages').rglob('*') if p.is_file()}
        if set(old) != set(actual) or any(hashlib.sha256(p.read_bytes()).hexdigest() != old[n]['sha256']
                                          for n, p in actual.items()):
            raise ValueError('Retained package content differs from the running release')
    if retained or args.pinned_components:
        for owner, prefix, paths in (
            ('platform/accounts', 'src', ['webos_accounts/guest_authority.py']),
            ('apps/linux', 'server', [f'guest_service/{name}.py' for name in (
                '__init__', 'authorization', 'coordinator', 'egress', 'frames', 'installation',
                'runtime', 'unix_transport', 'usage', 'usage_migration', 'usage_postgres', 'viewer', 'worker')]),
        ):
            pin = pins[owner]['commit']
            extensions[owner] = pin
            for source in paths:
                target = out / 'packages' / source
                selected = git(owner, 'show', pin + ':' + prefix + '/' + source)
                if args.pinned_components and target.is_file() and target.read_bytes() == selected:
                    continue
                if target.exists():
                    raise ValueError(f'Guest extension would replace {source}')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(selected)
        worker = git('apps/linux', 'show', extensions['apps/linux'] + ':scripts/serve-viewer-wire.py')
        (out / 'serve-viewer-wire.py').write_bytes(worker)
        for path in git('apps/linux', 'ls-tree', '-r', '--name-only', extensions['apps/linux'],
                        '--', 'server/guest_service/migrations').decode().splitlines():
            target = out / 'migrations' / 'guest-network' / Path(path).name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git('apps/linux', 'show', extensions['apps/linux'] + ':' + path))
    server = git('.', 'show', 'HEAD:scripts/run_development.py')
    assert server == (ROOT / 'scripts/run_development.py').read_bytes()
    (out / 'run_development.py').write_bytes(server)
    for name in ('app_previews.py', 'signed_postings.py'):
        (out / name).write_bytes(git('.', 'show', 'HEAD:scripts/' + name))
    owner = 'platform/accounts'
    management_pin = pins[owner]['commit']
    for name in ('management.py', 'credit_lifetime.py', 'directory.py'):
        module = 'webos_accounts/' + name
        (out / 'packages' / module).write_bytes(git(owner, 'show', management_pin + ':src/' + module))
    if args.pinned_components:
        migration_dir = 'migrations/postgres'
        for source in git(owner, 'ls-tree', '-r', '--name-only', management_pin, '--', migration_dir).decode().splitlines():
            target = out / source
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git(owner, 'show', management_pin + ':' + source))
        storage_pin = versions['platform/storage']
        for source in git('platform/storage', 'ls-tree', '-r', '--name-only', storage_pin, '--', migration_dir).decode().splitlines():
            target = out / 'migrations/storage' / Path(source).relative_to('migrations')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git('platform/storage', 'show', storage_pin + ':' + source))
        for app, package in (
            ('contracts', 'webos_contracts_backend'),
            ('accounting', 'webos_accounting_backend'),
            ('cardboard-studio', 'webos_cardboard_backend'),
            ('property-management', 'webos_property_backend'),
            ('records', 'webos_records_backend'),
            ('surveys', 'webos_surveys_backend'),
            ('workspace-wiki', 'webos_wiki_backend'),
            ('asset-register', 'webos_assets_backend'),
            ('hiring', 'webos_hiring_backend'),
            ('shifts', 'webos_shifts_backend'),
            ('fleet', 'webos_fleet_backend'),
            ('crm', 'webos_crm_backend'),
            ('help-desk', 'webos_helpdesk_backend'),
            ('legal-case-management', 'webos_legal_backend'),
            ('time-tracking', 'webos_time_backend'),
            ('invoicing', 'webos_invoice_backend'),
            ('expenses', 'webos_expense_backend'),
            ('childcare', 'webos_childcare_backend'),
            ('field-service', 'webos_field_service_backend'),
            ('turnover', 'webos_turnover_backend'),
            ('cap-table', 'webos_cap_table_backend'),
            ('point-of-sale', 'webos_pos_backend'),
            ('inventory', 'webos_inventory_backend'),
            ('webos-chat', 'webos_chat_backend'),
        ):
            component = 'apps/' + app
            pin = pins[component]['commit']
            versions[component] = pin
            sources = ['server/__init__.py', *git(component, 'ls-tree', '-r', '--name-only', pin,
                                                  '--', 'server/migrations').decode().splitlines()]
            if app == 'cardboard-studio':
                package_cardboard(out / package, pins, versions)
            if app == 'webos-chat':
                sources.append('server/postgres.py')
            for source in sources:
                target = out / package / Path(source).relative_to('server')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(git(component, 'show', pin + ':' + source))
        (out / 'reset-test-accounts.py').write_bytes(git('.', 'show', 'HEAD:deploy/test-maintenance/reset-test-accounts.py'))
        (out / 'backend-requirements.lock').write_bytes(git('.', 'show', 'HEAD:deploy/backend-requirements.lock'))
    owner = 'platform/ledger'
    ledger_pin = pins[owner]['commit']
    versions[owner] = ledger_pin
    for name in ('__init__.py', '__main__.py', 'gateway.py', 'ledger.py', 'postgres.py'):
        target = out / 'packages/webos_ledger' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git(owner, 'show', ledger_pin + ':src/webos_ledger/' + name))
    if args.pinned_components:
        prefix = 'migrations/postgres'
        for source in git(owner, 'ls-tree', '-r', '--name-only', ledger_pin, '--', prefix).decode().splitlines():
            target = out / 'migrations/ledger' / Path(source).relative_to('migrations')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git(owner, 'show', ledger_pin + ':' + source))
    (out / 'account_management_http.py').write_bytes(git('.', 'show', 'HEAD:scripts/account_management_http.py'))
    # The reset timer imports the same operator as the detached mail lifecycle test.
    for name in ("policy", "subject_mailboxes"):
        path = "deploy/mailcraft/" + name + ".py"
        (out / "packages" / ("mailcraft_policy.py" if name == "policy" else name + ".py")).write_bytes(git(".", "show", "HEAD:" + path))
    for module in ('access_policy', 'mail_control'):
        data = git('.', 'show', f'HEAD:deploy/mailcraft/{module}.py')
        (out / 'packages' / f'{module}.py').write_bytes(data)
    mail_gateway = git('.', 'show', 'HEAD:deploy/mailcraft/sso_gateway.py')
    (out / 'mailcraft_sso.py').write_bytes(mail_gateway)
    for name in git('.', 'ls-tree', '-r', '--name-only', 'HEAD', '--', 'scripts/webos_weather', 'scripts/webos_compute').decode().splitlines():
        target = out / Path(name).relative_to('scripts')
        target.parent.mkdir(parents=True, exist_ok=True)
        data = git('.', 'show', 'HEAD:' + name)
        assert data == (ROOT / name).read_bytes()
        target.write_bytes(data)
    for owner, module, names in (
        ('apps/gpu-monitor', 'gpu_monitor_backend', ('__init__.py', 'fleet.py')),
        ('apps/image-studio', 'image_studio_backend', ('__init__.py', 'gateway.py', 'render.py')),
        ('apps/remote-desktop', 'remote_desktop_backend', ('__init__.py', 'relay.py', 'sessions.py')),
        ('apps/webos-chat', 'webos_chat_backend', ('__init__.py', 'chat.py', 'live.py')),
    ):
        pin = pins[owner]['commit']
        versions[owner] = pin
        for name in names:
            target = out / module / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git(owner, 'show', pin + ':server/' + name))
    records = [{'path': p.relative_to(out).as_posix(), 'bytes': p.stat().st_size,
                'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(out.rglob('*')) if p.is_file()]
    value = {'schema': 'webos-viewer-backend/1', 'parentCommit': git('.', 'rev-parse', 'HEAD').decode().strip(),
             'components': versions, 'accountsPolicy': 'Exact retained source matching the current installed Accounts backend; no delegation-policy upgrade',
             'concurrentTransfers': 8, 'sharedConcurrentTransfers': 16, 'files': records}
    value['accountManagementSource'] = management_pin
    if args.pinned_components:
        value['accountsPolicy'] = 'Accounts and its PostgreSQL migrations built from the parent source pin'
        value['guestNetworkComponents'] = extensions
    if retained:
        value['guestNetworkComponents'] = extensions
        value['baseBackendParent'] = retained['parentCommit']
    if running:
        for name in ('guestNetworkComponents', 'baseBackendParent'):
            if name in running:
                value[name] = running[name]
    value.update(release_provenance(value['components'], value['parentCommit'], pins))
    (out / 'backend-release.json').write_text(json.dumps(value, indent=2) + '\n')
    if args.pinned_components:
        pinned_archive(archive, out)
    else:
        with tarfile.open(archive, 'w:gz') as tar:
            for file in sorted(out.rglob('*')):
                if file.is_file():
                    tar.add(file, arcname=file.relative_to(out).as_posix(), recursive=False)
    print(json.dumps({'archiveSHA256': hashlib.sha256(archive.read_bytes()).hexdigest(), 'bytes': archive.stat().st_size, 'files': len(records) + 1}))


if __name__ == '__main__':
    main()
