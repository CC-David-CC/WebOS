import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from package_craft_engine import digest, info
from solidcraft_account_overlay import ADDED, QCODEX, TOOLS, UPDATED, entries, prepare, validate_target


class TestSolidCraftAccount(unittest.TestCase):
    """Exercise the same sparse viewer checks with small synthetic bundles."""

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / 'sources'
        self.pair = self.root / 'pair'
        self.before = self.pair / 'previous'
        self.after = self.pair / 'proposed'
        self.catalog = {
            'cadcraft': {'files': {'index.mjs': info(b'CADCraft')}},
            'qcodex': {'files': {'index.mjs': info(b'old js'), 'index.css': info(b'old css')}},
        }
        self.signed = json.dumps([dict(name=t) for t in sorted(TOOLS)]).encode()
        self.old = {path: digest(('old ' + path).encode()) for path in UPDATED | {'untouched'}}
        self.new = dict(self.old)
        for name in ADDED | UPDATED:
            source = self.src / name.removeprefix('apps/')
            source.parent.mkdir(exist_ok=True, parents=True)
            data = name.encode()
            if name == 'apps/qcodex/solidcraft-mcp.mjs':
                data = (f"const catalogHash='{digest(self.signed)}';\n"
                        "new URL('solidcraft/mcp-tools.json',document.baseURI)").encode()
            source.write_bytes(data)
            self.new[name] = digest(data)
        self.inputs = dict(self.old, cad=digest(b'CAD source'))
        for root, table in [(self.before, self.old), (self.after, self.new)]:
            (root / 'cadcraft').mkdir(parents=True)
            (root / 'qcodex').mkdir()
            (root / 'cadcraft/index.mjs').write_bytes(b'CADCraft')
            (root / 'cadcraft/inputs.json').write_text(json.dumps({'cad': self.inputs['cad']}))
            (root / 'qcodex/inputs.json').write_text(json.dumps(table))
        (self.before / 'qcodex/index.mjs').write_bytes(b'old js')
        (self.before / 'qcodex/index.css').write_bytes(b'old css')
        (self.after / 'qcodex/index.mjs').write_bytes(b'new js ' + digest(self.signed).encode())
        (self.after / 'qcodex/index.css').write_bytes(b'new css')

    def load(self):
        return entries(self.src, self.pair, self.inputs, self.catalog, self.signed)

    def guide_pair(self):
        names = {'apps/qcodex/solidcraft-prism.mjs', 'apps/qcodex/desktop.mjs'}
        before = dict(self.new)
        for path in names:
            before[path] = digest(('older ' + path).encode())
        self.inputs.update(before)
        (self.before / 'qcodex/inputs.json').write_text(json.dumps(before))
        (self.after / 'qcodex/index.css').write_bytes(b'old css')
        return names

    def guide(self):
        return entries(self.src, self.pair, self.inputs, self.catalog, self.signed, guide_only=True)

    def test_guide_preserves_the_existing_engine_tools_and_stylesheet(self):
        expected = self.guide_pair()
        changes, outputs = self.guide()
        self.assertEqual(set(changes), expected)
        self.assertEqual(outputs['index.css'], b'old css')
        self.assertEqual(outputs['index.mjs'], (self.after / 'qcodex/index.mjs').read_bytes())
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            self.load()

    def test_guide_rejects_different_stylesheet_and_unchanged_entry(self):
        self.guide_pair()
        (self.after / 'qcodex/index.css').write_bytes(b'unrelated style')
        with self.assertRaisesRegex(ValueError, 'stylesheet'):
            self.guide()
        (self.after / 'qcodex/index.css').write_bytes(b'old css')
        (self.after / 'qcodex/index.mjs').write_bytes(b'old js')
        with self.assertRaisesRegex(ValueError, 'Missing updated QCodex'):
            self.guide()

    def test_guide_rejects_adapter_change_or_missing_simulation_guide(self):
        self.guide_pair()
        for path in ['apps/qcodex/solidcraft-mcp.mjs', 'apps/qcodex/solidcraft-prism.mjs']:
            trial = dict(self.new)
            if path.endswith('prism.mjs'):
                del trial[path]
            else:
                trial[path] = digest(b'new method')
            (self.after / 'qcodex/inputs.json').write_text(json.dumps(trial))
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'Unexpected'):
                self.guide()

    def test_guide_rejects_unrelated_source_drift_before_building(self):
        self.guide_pair()
        (self.src / 'qcodex/solidcraft-prism.mjs').write_text('uncommitted example')
        with self.assertRaisesRegex(ValueError, 'Stale QCodex source'):
            self.guide()

    def test_guide_cannot_rebuild_the_editor_or_mix_release_modes(self):
        from assemble_craft_refresh import assemble
        for key in ['only', 'solidcraft_account', 'solidcraft_drafts', 'cadcraft_pdf', 'device_marker_catalog']:
            other = ['solidcraft'] if key == 'only' else self.root
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'Use --prism-guide alone'):
                assemble(self.root, self.root, self.root, '', self.src, prism_guide=self.pair, **{key: other})


    def motor_pair(self):
        names = {'apps/qcodex/' + f for f in ('solidcraft-mcp.mjs', 'tool-warnings.mjs', 'desktop.mjs')}
        before = {k: digest(('older ' + k).encode()) if k in names else v for k, v in self.new.items()}
        self.inputs.update(before)
        (self.before / 'qcodex/inputs.json').write_text(json.dumps(before))
        (self.after / 'qcodex/index.css').write_bytes(b'old css')
        return names

    def results(self):
        return entries(self.src, self.pair, self.inputs, self.catalog, self.signed, motor_results=True)

    def test_motor_results_are_a_separate_qcodex_only_release(self):
        expected = self.motor_pair()
        changes, outputs = self.results()
        self.assertEqual(set(changes), expected)
        self.assertEqual(outputs['index.css'], b'old css')
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            self.guide()
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            self.load()
        self.guide_pair()
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            self.results()

    def test_motor_results_reject_style_drift_and_unrelated_changes(self):
        self.motor_pair()
        (self.after / 'qcodex/index.css').write_bytes(b'style change')
        with self.assertRaisesRegex(ValueError, 'stylesheet'):
            self.results()
        (self.after / 'qcodex/index.css').write_bytes(b'old css')
        table = dict(self.new)
        table['apps/qcodex/app-mcp.mjs'] = digest(b'new wire behavior')
        (self.after / 'qcodex/inputs.json').write_text(json.dumps(table))
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            self.results()

    def test_motor_results_check_signed_tools_and_source_hashes(self):
        self.motor_pair()
        (self.src / 'qcodex/tool-warnings.mjs').write_bytes(b'changed after compilation')
        with self.assertRaisesRegex(ValueError, 'Stale QCodex source'):
            self.results()
        (self.src / 'qcodex/tool-warnings.mjs').write_bytes(b'apps/qcodex/tool-warnings.mjs')
        self.signed = json.dumps([dict(name='new_tool')]).encode()
        with self.assertRaisesRegex(ValueError, 'Unexpected account tools'):
            self.results()

    def test_motor_results_must_be_standalone(self):
        from assemble_craft_refresh import assemble
        for key in ['only', 'solidcraft_account', 'solidcraft_drafts', 'cadcraft_pdf', 'device_marker_catalog', 'prism_guide']:
            other = ['solidcraft'] if key == 'only' else self.root
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'alone'):
                assemble(self.root, self.root, self.root, '', self.src, motor_results=self.pair, **{key: other})

    def test_changes_only_the_expected_browser_files(self):
        changes, outputs = self.load()
        self.assertEqual(set(changes), ADDED | UPDATED)
        self.assertEqual(set(outputs), {'index.css', 'index.mjs'})
        self.assertEqual(outputs['index.css'], b'new css')

    def test_only_one_release_mode(self):
        validate_target(['solidcraft'], None, None)
        for only in (None, [], ['cadcraft'], ['solidcraft', 'photocraft'], ['solidcraft'] * 2):
            with self.subTest(only=only), self.assertRaises(ValueError):
                validate_target(only, None, None)
        for other in [(self.root, None), (None, self.root)]:
            with self.subTest(other=other), self.assertRaises(ValueError):
                validate_target(['solidcraft'], *other)

    def test_cadcraft_must_be_identical(self):
        for name in ('inputs.json', 'index.mjs'):
            file = self.after / 'cadcraft' / name
            saved = file.read_bytes()
            file.write_bytes(b'changed')
            with self.subTest(file=name), self.assertRaisesRegex(ValueError, 'Unrelated CADCraft'):
                self.load()
            file.write_bytes(saved)

    def test_cadcraft_must_match_installed_bundle(self):
        self.catalog['cadcraft']['files']['index.mjs'] = info(b'another CADCraft')
        with self.assertRaisesRegex(ValueError, 'Wrong CADCraft baseline'):
            self.load()

    def test_input_snapshots_must_match_source(self):
        (self.src / 'qcodex/solidcraft-prism.mjs').write_bytes(b'another guide')
        with self.assertRaisesRegex(ValueError, 'Stale QCodex source'):
            self.load()

    def test_wrong_baseline(self):
        self.inputs['untouched'] = digest(b'unknown')
        with self.assertRaisesRegex(ValueError, 'Installed browser inputs'):
            self.load()

    def test_unrelated_changes_and_missing_files(self):
        for key in ('remove', 'add', 'modify', 'lost-edit'):
            data = dict(self.new)
            if key == 'remove':
                del data['untouched']
            elif key == 'add':
                data['new'] = digest(b'unexpected')
            elif key == 'modify':
                data['untouched'] = digest(b'changed')
            else:
                data['apps/qcodex/style.css'] = self.old['apps/qcodex/style.css']
            (self.after / 'qcodex/inputs.json').write_text(json.dumps(data))
            with self.subTest(kind=key), self.assertRaisesRegex(ValueError, 'Unexpected'):
                self.load()

    def test_added_files_cannot_replace_existing_inputs(self):
        self.inputs['apps/qcodex/tool-warnings.mjs'] = digest(b'existing')
        with self.assertRaisesRegex(ValueError, 'Unexpected browser input set'):
            self.load()

    def test_added_or_renamed_tools_rejected(self):
        self.signed = json.dumps([dict(name=t) for t in sorted(TOOLS | {'shell'})]).encode()
        with self.assertRaisesRegex(ValueError, 'Unexpected account tools'):
            self.load()

    def test_same_names_different_catalog_breaks_the_live_registration(self):
        # The generated desktop version can have the same names with more fields.
        self.signed = json.dumps([dict(name=t, extra=True) for t in sorted(TOOLS)]).encode()
        with self.assertRaisesRegex(ValueError, 'installed SolidCraft account catalog'):
            self.load()

    def test_output_must_retain_the_account_digest(self):
        (self.after / 'qcodex/index.mjs').write_bytes(b'compiled with another registry')
        with self.assertRaisesRegex(ValueError, 'Compiled catalog reference missing'):
            self.load()

    def test_both_previous_assets_must_reproduce(self):
        for file in ('index.mjs', 'index.css'):
            path = self.before / 'qcodex' / file
            saved = path.read_bytes()
            path.write_bytes(b'changed base')
            with self.subTest(name=file), self.assertRaisesRegex(ValueError, 'Wrong QCodex baseline'):
                self.load()
            path.write_bytes(saved)

    def test_both_new_assets_required(self):
        for file in ('index.mjs', 'index.css'):
            path = self.after / 'qcodex' / file
            saved = path.read_bytes()
            path.write_bytes((self.before / 'qcodex' / file).read_bytes())
            with self.subTest(name=file), self.assertRaisesRegex(ValueError, 'Missing updated QCodex'):
                self.load()
            path.write_bytes(saved)

    def test_device_override_not_replaced(self):
        with self.assertRaisesRegex(ValueError, 'Device overrides'):
            prepare(self.root, self.src, self.pair, {}, self.inputs, self.catalog,
                    {'qcodex': {}}, self.signed, True)

    def test_reused_compiler_must_match_the_installed_digest(self):
        compiler = self.root / 'scripts/build_cadcraft_pdf.mjs'
        compiler.parent.mkdir(exist_ok=True)
        compiler.write_bytes(b'other compiler')
        self.inputs['scripts/build_cadcraft_pdf.mjs'] = digest(b'installed')
        with self.assertRaisesRegex(ValueError, 'Browser compiler'):
            prepare(self.root, self.src, self.pair, {}, self.inputs, self.catalog,
                    self.catalog, self.signed, True)

    @patch('solidcraft_account_overlay.read_pins')
    def test_pin_update_keeps_repository_and_format(self, read_pins):
        compiler = self.root / 'scripts/build_cadcraft_pdf.mjs'
        compiler.parent.mkdir(exist_ok=True)
        compiler.write_bytes(b'installed')
        self.inputs['scripts/build_cadcraft_pdf.mjs'] = digest(compiler.read_bytes())
        old = dict(commit='a' * 64, objectFormat='sha256', url='previous')
        release = dict(lockedSources={QCODEX: old}, components={QCODEX: old['commit']},
                       sourceObjectFormats={QCODEX: 'sha256'})
        new = dict(old, commit='b' * 64)
        args = (self.root, self.src, self.pair, release, self.inputs, self.catalog,
                self.catalog, self.signed, True)
        read_pins.return_value = {QCODEX: dict(new, url='different')}
        with self.assertRaisesRegex(ValueError, 'repository'):
            prepare(*args)
        self.assertEqual(release['lockedSources'][QCODEX], old)
        read_pins.return_value = {QCODEX: new}
        changed, _, _ = prepare(*args)
        self.assertEqual(changed, {QCODEX: new['commit']})
        self.assertEqual(release['lockedSources'][QCODEX], new)


if __name__ == '__main__':
    unittest.main()
