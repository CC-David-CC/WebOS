"""Exercise mixed-format component assembly with real Git object databases."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import component_sources as sources
import package_viewer


def git(path, *args):
    return subprocess.check_output(['git', '-C', str(path), *args], text=True).strip()


def init(path, fmt):
    path.mkdir(parents=True)
    git(path, 'init', '-q', '-b', 'main', '--object-format=' + fmt)


def commit(path):
    git(path, 'add', '-A')
    git(path, 'commit', '-qm', 'Source revision')
    return git(path, 'rev-parse', 'HEAD')


class SourcePinsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.root = self.work / 'WebOS'
        self.url = 'https://components.example/Turnover.git'
        config = self.work / 'gitconfig'
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {
            'GIT_CONFIG_GLOBAL': str(config), 'GIT_CONFIG_NOSYSTEM': '1',
            'GIT_AUTHOR_NAME': 'Test', 'GIT_AUTHOR_EMAIL': 'test@example.invalid',
            'GIT_COMMITTER_NAME': 'Test', 'GIT_COMMITTER_EMAIL': 'test@example.invalid',
        }).start()
        self.remote = self.work / 'remote'
        git(self.work, 'config', '--global', 'url.' + self.remote.as_uri() + '.insteadOf', self.url)

    def assemble(self, parent_format='sha1', child_format='sha256'):
        init(self.root, parent_format)
        legacy = self.root / 'apps/wordcraft'
        init(legacy, parent_format)
        (legacy / 'index.mjs').write_text('export const word = 1;\n')
        self.legacy_oid = commit(legacy)
        git(self.root, 'update-index', '--add', '--cacheinfo', '160000,' + self.legacy_oid + ',apps/wordcraft')
        git(self.root, 'config', '-f', '.gitmodules', 'submodule.wordcraft.path', 'apps/wordcraft')
        git(self.root, 'config', '-f', '.gitmodules', 'submodule.wordcraft.url', '../wordcraft.git')
        (self.root / '.gitignore').write_text('/apps/turnover/\n')
        (self.root / 'package-lock.json').write_text('{}')
        self.legacy_parent = commit(self.root)
        init(self.remote, child_format)
        (self.remote / 'index.mjs').write_text('export const photo = 1;\n')
        self.pin = {'objectFormat': child_format, 'commit': commit(self.remote), 'url': self.url}
        self.set_lock({'apps/turnover': self.pin})
        self.checkout = self.root / 'apps/turnover'

    def set_lock(self, entries):
        data = {'schema': sources.SCHEMA, 'components': entries}
        (self.root / sources.LOCK).write_text(json.dumps(data))
        return commit(self.root)

    def test_packages_both_git_formats_and_sha256_file_digests(self):
        self.assemble()
        sources.checkout_source(self.root, 'apps/turnover', self.pin)
        sources.verify_checkout(self.checkout, self.pin)
        site = self.work / 'site'
        (site / 'notices').mkdir(parents=True)
        notices = self.root / 'platform/runtime/active-system/tools/app-builder/dependency-notices.json'
        notices.parent.mkdir(parents=True)
        notices.write_text('{}')
        inputs = []
        for name in ('apps/wordcraft/index.mjs', 'apps/turnover/index.mjs', 'package-lock.json'):
            payload = (self.root / name).read_bytes()
            inputs.append({'path': name, 'sha256': hashlib.sha256(payload).hexdigest()})
            target = site / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payload)
        build = {'schema': 'webos-existing-viewer-build/1', 'sourceInputs': inputs,
                 'engine': {}, 'apps': ['wordcraft', 'turnover']}
        (site / 'viewer-build.json').write_text(json.dumps(build))
        (site / 'viewer-profile.json').write_text(json.dumps({'apps': build['apps']}))
        registry = site / 'assets/desktop/apps.json'
        registry.parent.mkdir(parents=True)
        registry.write_text(json.dumps({'apps': [{'id': key} for key in build['apps']]}))
        archive = self.work / 'release.tar.gz'
        with patch.object(package_viewer, 'ROOT', self.root), patch.object(
                sys, 'argv', ['package_viewer', '--site', str(site), '--archive', str(archive)]), contextlib.redirect_stdout(io.StringIO()):
            package_viewer.main()
        with tarfile.open(archive) as bundle:
            release = json.load(bundle.extractfile('viewer-release.json'))
            for item in release['files']:
                content = bundle.extractfile(item['path']).read()
                self.assertEqual(hashlib.sha256(content).hexdigest(), item['sha256'])
        self.assertEqual(release['components']['apps/wordcraft'], self.legacy_oid)
        self.assertEqual(release['components']['apps/turnover'], self.pin['commit'])
        self.assertEqual(sources.verify_release(release), {'.': 'sha1', 'apps/wordcraft': 'sha1', 'apps/turnover': 'sha256'})
        self.assertEqual(release['lockedSources']['apps/turnover'], self.pin)
        release['sourceObjectFormats']['apps/turnover'] = 'sha1'
        with self.assertRaises(ValueError):
            sources.verify_release(release)

    def test_historical_and_staged_pins(self):
        self.assemble()
        self.assertNotIn('apps/turnover', sources.read_pins(self.root, self.legacy_parent))
        old = {'schema': 'webos-existing-viewer-release/1', 'parentCommit': self.legacy_parent,
               'components': {'apps/wordcraft': self.legacy_oid}, 'files': []}
        self.assertEqual(sources.verify_release(old), {'.': 'sha1', 'apps/wordcraft': 'sha1'})
        (self.root / sources.LOCK).write_text(json.dumps({'schema': sources.SCHEMA, 'components': {}}))
        git(self.root, 'add', sources.LOCK)
        self.assertNotIn('apps/turnover', sources.read_pins(self.root, ':'))
        self.assertIn('apps/turnover', sources.read_pins(self.root))

    def test_sha256_parent_can_retain_sha1_source(self):
        self.assemble('sha256', 'sha1')
        sources.checkout_source(self.root, 'apps/turnover', self.pin)
        pins = sources.read_pins(self.root)
        self.assertEqual(pins['apps/wordcraft']['objectFormat'], 'sha256')
        sources.verify_checkout(self.checkout, pins['apps/turnover'])

    def test_update_is_repeatable_and_preserves_local_changes(self):
        self.assemble()
        sources.checkout_source(self.root, 'apps/turnover', self.pin)
        sources.checkout_source(self.root, 'apps/turnover', self.pin)
        (self.remote / 'index.mjs').write_text('export const photo = 2;\n')
        updated = {**self.pin, 'commit': commit(self.remote)}
        (self.checkout / 'index.mjs').write_text('local change')
        with self.assertRaisesRegex(ValueError, 'local changes'):
            sources.checkout_source(self.root, 'apps/turnover', updated)
        self.assertEqual((self.checkout / 'index.mjs').read_text(), 'local change')
        git(self.checkout, 'restore', 'index.mjs')
        sources.checkout_source(self.root, 'apps/turnover', updated)
        sources.verify_checkout(self.checkout, updated)

    def test_rejects_ambiguous_paths_and_mislabeled_or_short_ids(self):
        self.assemble()
        for entries in ({'apps/wordcraft': self.pin}, {'../turnover': self.pin},
                        {'apps/turnover': {**self.pin, 'objectFormat': 'sha1'}},
                        {'apps/turnover': {**self.pin, 'commit': self.pin['commit'][:45]}}):
            self.set_lock(entries)
            with self.assertRaises(ValueError):
                sources.read_pins(self.root)
        for oid in ['0'*64, 'A'*40, 'b'*39, 'b'*41, 'b'*63, 'b'*65, None]:
            with self.assertRaises(ValueError):
                sources.object_format(oid)

    def test_receipt_never_accepts_sha1_for_file_bytes(self):
        release = {'schema': 'webos-existing-viewer-release/1', 'parentCommit': 'a'*40,
                   'components': {}, 'files': [{'path': 'app.mjs', 'sha256': 'b'*40}]}
        with self.assertRaisesRegex(ValueError, 'file digest'):
            sources.verify_release(release)


if __name__ == '__main__':
    unittest.main()
