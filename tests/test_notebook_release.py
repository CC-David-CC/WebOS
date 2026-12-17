"""A good viewer hash alone does not mean the new Notebook will start."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

DEPLOY = Path(__file__).resolve().parents[1] / 'deploy'
sys.path.insert(0, str(DEPLOY))
try:
    from check_notebook_release import LAB, REGISTRY, checked_notebook, check_config
    from viewer_notebook_policy import with_notebook_runtime
finally:
    sys.path.pop(0)


def metadata(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


class NotebookRelease(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.directory = 'assets/desktop/apps/notebook/' + 'b' * 64 + '/'
        self.files = {'index.mjs': b'entry', LAB: b'lab'}
        self.item = dict(id='notebook', bundleSHA256='b' * 64, path=self.directory + 'index.mjs',
                         files={k: metadata(v) for k, v in self.files.items()})
        self.old = '/assets/desktop/apps/notebook/' + 'a' * 64 + '/node_modules/jupyterlite/*'
        self.fresh = '/' + self.directory + 'node_modules/jupyterlite/*'
        self.config = ('@other_viewer not path / ' + self.old + '\n'
                       '@notebookRuntime path ' + self.old + '\n'
                       'header @notebookRuntime X-Test unchanged\n')
        self.bundle()

    def bundle(self):
        raw = {self.directory + k: v for k, v in self.files.items()}
        raw[REGISTRY] = json.dumps({'apps': [self.item]}).encode()
        entries = []
        for key, data in raw.items():
            name = self.root / key
            name.parent.mkdir(exist_ok=True, parents=True)
            name.write_bytes(data)
            entries.append(dict(path=key, **metadata(data)))
        (self.root / 'viewer-release.json').write_text(json.dumps({'files': entries}))

    def test_current_hash_appears_in_both_matchers_only(self):
        registry, lab, version = checked_notebook(self.root)
        self.assertEqual(lab, self.directory + LAB)
        self.assertEqual(version, metadata((self.root / 'viewer-release.json').read_bytes())['sha256'])
        with self.assertRaisesRegex(ValueError, 'Missing current'):
            check_config(self.config, registry)
        candidate = with_notebook_runtime(self.config, registry)
        self.assertEqual(candidate.count(self.old), 2)
        self.assertEqual(candidate.count(self.fresh), 2)
        self.assertEqual(candidate.replace(' ' + self.fresh, ''), self.config)
        self.assertEqual(candidate, with_notebook_runtime(candidate, registry))
        check_config(candidate, registry)

    def test_either_partial_change_fails(self):
        registry, _, _ = checked_notebook(self.root)
        for line in (0, 1):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, 'different runtimes'):
                lines = self.config.splitlines()
                lines[line] += ' ' + self.fresh
                check_config('\n'.join(lines), registry)

    def test_no_matchers_or_duplicate_matchers_fail(self):
        registry, _, _ = checked_notebook(self.root)
        for config in ('', self.config * 2, self.config.replace(self.old, '')):
            with self.subTest(config=config), self.assertRaises(ValueError):
                check_config(config, registry)

    def test_mismatched_viewer_files_fail(self):
        for path in (REGISTRY, self.directory + LAB, self.directory + 'index.mjs'):
            self.bundle()
            (self.root / path).write_bytes(b'wrong')
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'manifest mismatch'):
                checked_notebook(self.root)

    def test_registry_with_wrong_file_digest_or_path_fails(self):
        original = deepcopy(self.item)
        for key in ('path', 'bundleSHA256', 'files'):
            self.item = deepcopy(original)
            if key == 'files':
                self.item[key][LAB]['sha256'] = 'a' * 64
            else:
                self.item[key] = '../another-directory'
            self.bundle()
            with self.subTest(field=key), self.assertRaises(ValueError):
                checked_notebook(self.root)


if __name__ == '__main__':
    unittest.main()
