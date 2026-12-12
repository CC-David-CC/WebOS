import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from reconcile_viewer_sources import compare, reconcile, root_entries

OLD, NEW = 'a'*40, 'b'*40
PATH = 'apps/webos-chat'


def tree(files):
    entries, data = [], b''
    for name, value in sorted(files.items()):
        mode = 0o40000 if '.' not in name else 0o100644
        entries.append(dict(name=name, mode=mode, oid=value))
        data += f'{mode:o} {name}\0'.encode()+bytes.fromhex(value)
    return dict(entries=entries, oid=hashlib.sha1(f'tree {len(data)}\0'.encode()+data).hexdigest())


class Reconciliation(unittest.TestCase):
    def setUp(self):
        self.inputs = [PATH+'/app.mjs']
        self.backend = {'components': {PATH: NEW}, 'digest': 'a'*64}
        self.trees = dict(deployed=dict(oid=OLD, tree=tree({'app.mjs': OLD, 'server': OLD})),
                          selected=dict(oid=NEW, tree=tree({'app.mjs': OLD, 'server': NEW})))

    def compare(self):
        return compare(PATH, OLD, NEW, self.trees, self.backend, self.inputs)

    def test_incomplete_tree(self):
        self.trees['selected']['tree']['entries'].pop()
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            root_entries(self.trees['selected'], NEW)

    def test_server_revision_required(self):
        self.backend['components'][PATH] = OLD
        with self.assertRaisesRegex(ValueError, 'backend'):
            self.compare()

    def test_changed_browser_code(self):
        self.trees['selected']['tree'] = tree({'app.mjs': NEW, 'server': NEW})
        with self.assertRaisesRegex(ValueError, 'Browser source'):
            self.compare()

    def test_server_path_used_by_browser(self):
        self.inputs.append(PATH+'/server/shared.mjs')
        with self.assertRaisesRegex(ValueError, 'affected'):
            self.compare()

    def test_documentation_may_be_packaged(self):
        for field in ('deployed', 'selected'):
            docs = tree({'webos-qa': self.trees[field]['oid'], 'license.txt': OLD})
            self.trees.setdefault('docs', {})[field] = docs
            self.trees[field]['tree'] = tree({'docs': docs['oid'], 'app.mjs': OLD})
        self.inputs.append(PATH+'/docs/license.txt')
        self.assertEqual(self.compare(), ['docs/webos-qa'])
        self.inputs.append(PATH+'/docs/webos-qa/report.md')
        with self.assertRaisesRegex(ValueError, 'affected'):
            self.compare()

    def test_retain_history(self):
        release = {'components': {PATH: OLD}, 'appOverlays': [{'previous': 1}]}
        build = {'sourceInputs': [{'path': self.inputs[0]}], 'appOverlays': [{'previous': 1}]}
        registry = {'apps': [{'id': 'webos-chat', 'bundleSHA256': 'd'*64}]}
        pins = {PATH: {'commit': NEW}}
        proof = {'trees': {PATH: self.trees}, 'backend': self.backend, 'bundles': {},
                 'parent': 'c'*40, 'baseline': 'e'*64}
        with self.assertRaisesRegex(ValueError, 'Unverified'):
            reconcile(release, build, registry, pins, proof)
        self.assertEqual(release['components'][PATH], OLD)
        proof['bundles']['webos-chat'] = 'd'*64
        changes = reconcile(release, build, registry, pins, proof)
        self.assertEqual(changes[PATH]['previous'], OLD)
        self.assertEqual(release['components'][PATH], NEW)
        self.assertEqual(release['appOverlays'][0], {'previous': 1})
        self.assertEqual(release['appOverlays'], build['appOverlays'])
