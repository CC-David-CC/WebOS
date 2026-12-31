"""Exercise the release-only transformations on small, disposable inputs."""
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from package_craft_engine import compressed, digest, encode, linked_commands, notices, public_wasm, registry, resources, solidcraft_bindings, write

MAGIC = b'\x00asm\x01\x00\x00\x00'


class CraftRefreshTests(unittest.TestCase):
    def test_remaps_only_data_with_all_offsets_preserved(self):
        checkout = Path('/private/build/source-directory/figcraft')
        source = b'/private/build/source-directory/crate/src/lib.rs'
        # One passive data segment. The custom section is an independent sentinel.
        custom = b'\x00\x04\x03abc'
        data = b'\x01\x01' + bytes([len(source)]) + source
        section = b'\x0b' + bytes([len(data)]) + data
        before = MAGIC + custom + section + custom
        after = public_wasm(before, checkout)
        self.assertEqual(len(before), len(after))
        self.assertTrue(after.startswith(MAGIC + custom + section[:5]))
        self.assertTrue(after.endswith(b'/crate/src/lib.rs' + custom))
        self.assertNotIn(b'/private/', after)
        self.assertEqual(public_wasm(after, checkout), after)

    def test_unexpected_private_path_outside_data_is_rejected(self):
        name = b'/private/build/source-directory'
        module = MAGIC + bytes([0, len(name)+2, len(name)+1]) + name + b'/'
        with self.assertRaises(ValueError):
            public_wasm(module, Path(name.decode()) / 'figcraft')

    def test_truncated_module_is_rejected(self):
        with self.assertRaises(ValueError):
            public_wasm(MAGIC + b'\x0b\x1fabc', Path('/private/build/figcraft'))

    def test_damaged_transport_cache_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            self.assertEqual(gzip.decompress(compressed(folder, MAGIC)), MAGIC)
            (folder / (digest(MAGIC) + '.gz')).write_bytes(gzip.compress(b'different'))
            with self.assertRaises(ValueError):
                compressed(folder, MAGIC)

    def test_bundle_digest_uses_compact_utf8(self):
        entry = {'index.mjs': {'bytes': 17, 'sha256': 'a'*64}}
        self.assertEqual(encode(entry), json.dumps(entry, separators=(',', ':')).encode())

    def test_registry_must_have_unique_tools(self):
        for tools in ([], {}, [{'name': 'open'}, {'name': 'open'}]):
            with self.assertRaises(ValueError):
                registry(encode(tools))
        data = encode([{'name': 'open'}, {'name': 'close'}])
        self.assertEqual(registry(data), data)

    def test_signed_catalog_is_compatible_with_native_extensions(self):
        def tools(fields, required):
            entry = {'name': 'open', 'inputSchema': {'required': required, 'properties': dict.fromkeys(fields, {})}}
            return encode([entry])
        stable = tools(['path'], ['path'])
        newer = tools(['path', 'option'], ['path'])
        hashes = linked_commands(stable, newer)
        self.assertEqual(hashes['signedSHA256'], digest(stable))
        self.assertEqual(hashes['generatedSHA256'], digest(newer))
        with self.assertRaises(ValueError):
            linked_commands(newer, stable)
        with self.assertRaises(ValueError):
            linked_commands(stable, tools(['path', 'option'], ['path', 'option']))
        with self.assertRaises(ValueError):
            linked_commands(stable, newer.replace(b'open', b'create'))

    def test_resources_reject_a_different_translation_revision(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            (folder / 'webos').mkdir()
            (folder / 'webos/craft-fonts.rev').write_text('a'*40)
            (folder / 'craft-i18n.rev').write_text('b'*40)
            with patch.dict('os.environ', CRAFT_FONTS_DIR=root, CRAFT_I18N_DIR=root):
                with patch('package_craft_engine.git', side_effect=['a'*40, '', 'c'*40]):
                    with self.assertRaisesRegex(ValueError, 'CRAFT_I18N_DIR'):
                        resources('wordcraft', folder)

    def test_font_data_and_credits_are_checked_together(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            files = {'CRAFT_FONTS_DIR': (folder, 'a'*40)}
            for path in ('LICENSE-APACHE', 'LICENSE-MIT', 'ATTRIBUTION.md', 'fonts/OFL.txt'):
                write(folder, path, b'credits')
            write(folder, 'fonts/face.ttf', b'face')
            entry = f'Test | Regular | fonts/face.ttf | Latn | OFL | fonts/OFL.txt | {digest(b"face")} | test'
            write(folder, 'fonts/manifest.txt', entry.encode())
            self.assertEqual(len(notices(files)), 4)
            write(folder, 'fonts/face.ttf', b'unexpected')
            with self.assertRaisesRegex(ValueError, 'Font manifest'):
                notices(files)

    def test_optional_latin_fonts_include_credits_and_verify_their_digest(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            revision = 'b' * 40
            files = {'CRAFT_FONTS_DIR': (folder, revision)}
            for path in ('LICENSE-APACHE', 'LICENSE-MIT', 'ATTRIBUTION.md'):
                write(folder, path, b'credits')
            write(folder, 'fonts/manifest.txt', b'# no primary faces\n')
            write(folder, 'fonts/inter/Inter.ttf', b'face')
            entry = f'Inter | Regular | fonts/inter/Inter.ttf | Latn | OFL | fonts/inter/OFL.txt | {digest(b"face")} | test'
            write(folder, 'fonts/latin-manifest.txt', entry.encode())
            with self.assertRaisesRegex(ValueError, 'Missing notice'):
                notices(files)
            write(folder, 'fonts/inter/OFL.txt', b'Inter license')
            self.assertEqual(notices(files)[f'notices/fonts/{revision}/fonts/inter/OFL.txt'], b'Inter license')
            write(folder, 'fonts/inter/Inter.ttf', b'changed')
            with self.assertRaisesRegex(ValueError, 'Font manifest'):
                notices(files)

    def test_solidcraft_supplies_the_quickjs_clock_in_generated_glue(self):
        js = 'import * as import3 from "env"\nexport const imports = { "env": import3 };'
        symbol = b'__rquickjs_host_now_us'
        result = solidcraft_bindings(js, symbol)
        self.assertNotIn('from "env"', result)
        self.assertIn('const import3 = { __rquickjs_host_now_us: () => Date.now() * 1000 };', result)
        self.assertTrue(result.endswith('export const imports = { "env": import3 };'))
        for unexpected, module in [('', symbol), (js, b''), (js + '\n' + js, symbol)]:
            with self.assertRaisesRegex(ValueError, 'QuickJS'):
                solidcraft_bindings(unexpected, module)

    def test_staging_paths_are_relative(self):
        with tempfile.TemporaryDirectory() as root:
            for path in ('../escaped', '/absolute', 'gridcraft/../other', 'x\\y'):
                with self.assertRaises(ValueError):
                    write(Path(root), path, b'abcd')


if __name__ == '__main__':
    unittest.main()
