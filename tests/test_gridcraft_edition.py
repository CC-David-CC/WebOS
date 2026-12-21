"""Offline packaging tests with synthetic GridCraft payloads."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from package_viewer import check_gridcraft_edition


def record(path, data):
    return dict(path=path, bytes=len(data), sha256=sha256(data).hexdigest())


class GridCraftEditionTests(unittest.TestCase):
    def setUp(self):
        files = [record('index.html', b'<canvas>'), record('gridcraft.js', b'load'),
                 record('gridcraft_bg.wasm', b'\0asm'), record('mcp-tools.json', b'[]')]
        self.receipt = json.dumps(dict(component='gridcraft', sourceCommit='a' * 40, files=files)).encode()
        digest = sha256(self.receipt).hexdigest()
        self.prefix = 'gridcraft/' + digest
        self.engine = dict(sourceCommit='a' * 40, directory=self.prefix, receiptSHA256=digest,
                           bytes=sum(f['bytes'] for f in files))
        self.rows = [dict(r, path=self.prefix + '/' + r['path']) for r in files]
        self.rows += [record(self.prefix + '/component-build.json', self.receipt),
                      record('gridcraft/mcp-tools.json', b'[]'), record('other/index.html', b'other')]

    def check(self):
        return check_gridcraft_edition(self.engine, self.receipt, self.rows)

    def test_catalog_size_counted_once_in_addition_to_the_complete_edition(self):
        self.assertEqual(self.check(), 2)

    def test_cannot_choose_an_unrelated_directory(self):
        for value in ('gridcraft', 'gridcraft/../other', 'other/' + self.engine['receiptSHA256']):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.engine['directory'] = value
                self.check()

    def test_catalog_must_be_identical(self):
        self.rows[-2] = record('gridcraft/mcp-tools.json', b'{}')
        with self.assertRaises(ValueError):
            self.check()

    def test_replaced_engine_with_same_length_fails(self):
        self.rows[1] = record(self.rows[1]['path'], b'dead')
        with self.assertRaises(ValueError):
            self.check()

    def test_missing_file_fails(self):
        self.rows.pop(2)
        with self.assertRaises(ValueError):
            self.check()

    def test_extra_legacy_code_in_a_clean_package_fails(self):
        self.rows.append(record('gridcraft/gridcraft.js', b'old'))
        with self.assertRaises(ValueError):
            self.check()

    def test_receipt_tied_to_pin_and_hash(self):
        with self.assertRaises(ValueError):
            check_gridcraft_edition(self.engine, self.receipt + b' ', self.rows)
        with self.assertRaises(ValueError):
            check_gridcraft_edition(dict(self.engine, sourceCommit='b' * 40), self.receipt, self.rows)


if __name__ == '__main__':
    unittest.main()
