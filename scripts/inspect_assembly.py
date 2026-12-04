#!/usr/bin/env python3
"""Inspect source composition without fetching, building, or touching account state."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from component_sources import read_pins, verify_checkout

PLATFORM = frozenset(('runtime', 'desktop', 'login', 'accounts', 'storage', 'rendezvous', 'publication'))
SHARED_ROLES = {name: 'libraries' for name in (
    'craft-libs', 'egui', 'codemirror', 'gltf-transform', 'wavesurfer', 'tone',
    'zip', 'mermaid', 'echarts', 'plotly', 'pdfme', 'maplibre', 'transformers',
    'trystero', 'tanstack-virtual', 'webtorrent', 'yjs', 'learning-game-core', 'network-policy', 'winit')}
SHARED_ROLES.update({'craft-fonts': 'assets', 'craft-i18n': 'assets',
                     'craft-common-actions': 'tooling', 'rooms': 'legacy'})
CORE = frozenset(('runtime', 'desktop', 'login', 'accounts', 'storage', 'files', 'wordcraft'))


def organized_path(component, path):
    parts = Path(path).parts
    role = SHARED_ROLES.get(component, 'platform' if component in PLATFORM else
                            'engines' if component.startswith('engine-') else 'apps')
    return (len(parts) == 2 and parts[0] == role and
            '..' not in parts and not Path(path).is_absolute())


def git(root, *args):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0')
    result = subprocess.run(['git', '--no-optional-locks', '-c', 'core.fsmonitor=false',
                             '-c', 'core.hooksPath=/dev/null', '-C', str(root), *args],
                            env=env, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError('Local Git inspection failed: ' + ' '.join(args[:2]))
    return result.stdout.strip()


def inspect(root):
    root = Path(root).resolve()
    pins = read_pins(root, ':')
    links = {path: pin['commit'] for path, pin in pins.items() if 'url' not in pin}
    records = []
    errors = []
    for line in git(root, 'config', '--file', str(root / '.gitmodules'), '--get-regexp',
                    r'^submodule\..*\.path$').splitlines():
        key, path = line.split(None, 1)
        component = key[len('submodule.'):-len('.path')]
        url = git(root, 'config', '--file', str(root / '.gitmodules'), '--get', key[:-4] + 'url')
        if not re.fullmatch(r'[a-z][a-z0-9-]*', component):
            errors.append('Invalid component identity')
            continue
        if not organized_path(component, path):
            errors.append('Component outside organized source layout: ' + path)
        if url != '../' + component + '.git':
            errors.append('Unexpected sibling origin URL: ' + component)
        if path not in links:
            errors.append('Submodule path lacks a Git link: ' + path)
            continue
        child = root / path
        try:
            head = git(child, 'rev-parse', 'HEAD')
            git_dir = Path(git(child, 'rev-parse', '--absolute-git-dir'))
            if head != links[path]:
                errors.append('Checkout differs from selected commit: ' + path)
            if not git_dir.is_relative_to(root / '.git' / 'modules'):
                errors.append('Component metadata outside this assembly: ' + path)
            if (git_dir / 'objects/info/alternates').exists():
                errors.append('Component depends on an object alternate: ' + path)
            if git(child, 'status', '--porcelain', '--untracked-files=all'):
                errors.append('Component has uncommitted changes: ' + path)
            records.append({'id': component, 'path': path, 'commit': head, 'objectFormat': pins[path]['objectFormat']})
        except (RuntimeError, OSError):
            errors.append('Component checkout unavailable: ' + path)
    if set(links) != {r['path'] for r in records}:
        errors.append('Git links and available component checkouts disagree')
    for path, pin in pins.items():
        if 'url' not in pin:
            continue
        child = root / path
        try:
            verify_checkout(child, pin)
            if git(child, 'status', '--porcelain', '--untracked-files=all'):
                errors.append('Component has uncommitted changes: ' + path)
            records.append({'id': child.name, 'path': path, 'commit': pin['commit'],
                            'objectFormat': pin['objectFormat']})
        except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError):
            errors.append('Locked component checkout missing or mismatched: ' + path)
    return {'parent_commit': git(root, 'rev-parse', 'HEAD'), 'components': records,
            'component_count': len(records), 'missing_core_sources': sorted(CORE - {r['id'] for r in records}),
            'errors': errors, 'scope': 'source composition only; no functional readiness claim'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument('--require-core', action='store_true')
    args = parser.parse_args()
    report = inspect(args.root)
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if report['errors'] or args.require_core and report['missing_core_sources'] else 0)
