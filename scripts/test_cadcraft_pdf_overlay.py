from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from package_craft_engine import digest, info
from cadcraft_pdf_overlay import CHANGED, entries, validate_target


class TestBrowserEntries(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.sources = self.root / 'sources'
        self.pair = self.root / 'build'
        self.inputs, self.catalog = {}, {}
        for app, keys in CHANGED.items():
            previous = self.pair / 'previous' / app
            proposed = self.pair / 'proposed' / app
            for folder in (previous, proposed):
                folder.mkdir(parents=True)
                if app == 'qcodex':
                    (folder / 'index.css').write_bytes(b'same styles')
            old = {'common.mjs': digest(b'keep')}
            new = old.copy()
            for name in keys:
                file = self.root / (name.replace('apps/', 'sources/', 1) if name.startswith('apps/') else name)
                file.parent.mkdir(exist_ok=True, parents=True)
                file.write_bytes(('after ' + name).encode())
                old[name] = digest(('before ' + name).encode())
                new[name] = digest(file.read_bytes())
            self.inputs.update(old)
            (previous / 'inputs.json').write_text(json.dumps(old))
            (proposed / 'inputs.json').write_text(json.dumps(new))
            (previous / 'index.mjs').write_bytes(b'previous')
            (proposed / 'index.mjs').write_bytes(b'proposed')
            files = {'index.mjs': info(b'previous')}
            if app == 'qcodex':
                files['index.css'] = info(b'same styles')
            self.catalog[app] = {'files': files}

    def load(self):
        return entries(self.root, self.sources, self.pair, self.inputs, self.catalog)

    def test_only_the_two_editors_and_expected_sources_are_replaced(self):
        changes, scripts = self.load()
        self.assertEqual(set(changes), set().union(*CHANGED.values()))
        self.assertEqual(scripts, {'cadcraft': b'proposed', 'qcodex': b'proposed'})

    def test_unrelated_change(self):
        p = self.pair / 'proposed/qcodex/inputs.json'
        data = json.loads(p.read_bytes())
        data['common.mjs'] = digest(b'other')
        p.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            self.load()

    def test_mismatched_checkout(self):
        (self.sources / 'qcodex/cadcraft-mcp.mjs').write_bytes(b'wrong code')
        with self.assertRaisesRegex(ValueError, 'different source'):
            self.load()

    def test_previous_bundle_must_reproduce_the_installed_code(self):
        (self.pair / 'previous/cadcraft/index.mjs').write_bytes(b'wrong base')
        with self.assertRaisesRegex(ValueError, 'reproduce'):
            self.load()

    def test_unexpected_input(self):
        del self.inputs['common.mjs']
        with self.assertRaisesRegex(ValueError, 'inputs'):
            self.load()

    def test_unchanged_css(self):
        (self.pair / 'proposed/qcodex/index.css').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'style'):
            self.load()

    def test_cli_scope(self):
        validate_target(['cadcraft'], None)
        validate_target(['texturecraft', 'cadcraft'], None)
        for apps in (None, ['texturecraft'], ['cadcraft', 'solidcraft'], ['cadcraft', 'cadcraft']):
            with self.subTest(apps=apps), self.assertRaises(ValueError):
                validate_target(apps, None)
        with self.assertRaises(ValueError):
            validate_target(['cadcraft'], self.pair)


if __name__ == '__main__':
    unittest.main()
