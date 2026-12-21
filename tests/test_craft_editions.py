"""Trusted launcher inputs and transformed SolidCraft bootstraps."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from package_viewer import validate_pinned_engine


def sha(data):
    return sha256(data).hexdigest()


def record(name, data):
    return dict(path=name, sha256=sha(data), bytes=len(data))


class CraftEditions(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)

    def fixture(self, app):
        body = b'import "./engine.mjs";'
        inline = b'<script type="module">' + body + b'</script>'
        native = {'index.html': b'<main></main>' + inline, 'engine.wasm': b'engine',
                  'engine.mjs': b'const ready = true;', 'mcp-tools.json': b'[]'}
        files = [record(name, data) for name, data in native.items()]
        raw = json.dumps(dict(component=app, sourceCommit='2' * 40, files=files)).encode()
        prefix = app + '/' + sha(raw)
        folder = self.root / prefix
        folder.mkdir(parents=True)
        if app == 'solidcraft':
            name = 'webos-boot-' + sha(body)[:16] + '.mjs'
            native[name] = body
            native['index.html'] = native['index.html'].replace(
                inline, ('<script type="module" src="./' + name + '"></script>').encode())
        engine = dict(directory=prefix, sourceCommit='2' * 40, receiptSHA256=sha(raw),
                      bytes=sum(map(len, native.values())))
        native['component-build.json'] = raw
        for name, data in native.items():
            (folder / name).write_bytes(data)
        rows = [record(prefix + '/' + name, data) for name, data in native.items()]
        rows.append(record(app + '/mcp-tools.json', native['mcp-tools.json']))
        return folder, engine, rows

    def test_catalog_and_all_engine_files_are_bound_to_one_release(self):
        for app in ('gridcraft', 'deckcraft', 'pdfcraft', 'solidcraft'):
            with self.subTest(app=app):
                folder, engine, rows = self.fixture(app)
                raw, extra = validate_pinned_engine(self.root, app, engine, rows)
                self.assertEqual(raw, (folder / 'component-build.json').read_bytes())
                self.assertEqual(extra, 2)
                for i in range(len(rows)):
                    altered = rows[:]
                    altered[i] = dict(altered[i], sha256='0' * 64)
                    with self.assertRaises(ValueError):
                        validate_pinned_engine(self.root, app, engine, altered)

    def test_rename_and_rehash_of_a_modified_bootstrap_is_rejected(self):
        folder, engine, rows = self.fixture('solidcraft')
        old, = folder.glob('webos-boot-*.mjs')
        body = b'import "./unsafe.mjs";'
        new = folder / ('webos-boot-' + sha(body)[:16] + '.mjs')
        new.write_bytes(body)
        html = folder / 'index.html'
        html.write_text(html.read_text().replace(old.name, new.name))
        for i, row in enumerate(rows):
            if row['path'].endswith(old.name):
                rows[i] = record(engine['directory'] + '/' + new.name, body)
            if row['path'].endswith('index.html'):
                rows[i] = record(row['path'], html.read_bytes())
        with self.assertRaisesRegex(ValueError, 'differs'):
            validate_pinned_engine(self.root, 'solidcraft', engine, rows)

    def test_javascript_cannot_be_sourced_outside_the_edition(self):
        folder, engine, rows = self.fixture('solidcraft')
        html = folder / 'index.html'
        html.write_text(html.read_text().replace('src="./', 'src="../'))
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            validate_pinned_engine(self.root, 'solidcraft', engine, rows)

    def test_source_and_identifier_cannot_be_swapped_between_editors(self):
        _, engine, rows = self.fixture('deckcraft')
        with self.assertRaisesRegex(ValueError, 'source'):
            validate_pinned_engine(self.root, 'deckcraft', dict(engine, sourceCommit='3' * 40), rows)
        with self.assertRaisesRegex(ValueError, 'digest'):
            validate_pinned_engine(self.root, 'deckcraft', dict(engine, receiptSHA256='../pdfcraft'), rows)
        with self.assertRaisesRegex(ValueError, 'edition'):
            validate_pinned_engine(self.root, 'deckcraft', dict(engine, directory='pdfcraft'), rows)

    def test_duplicate_entries_cannot_be_hidden_by_a_dictionary(self):
        _, engine, rows = self.fixture('pdfcraft')
        with self.assertRaisesRegex(ValueError, 'differs'):
            validate_pinned_engine(self.root, 'pdfcraft', engine, rows + rows[:1])


if __name__ == '__main__':
    unittest.main()
