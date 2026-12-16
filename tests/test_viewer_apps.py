"""Run with python3 -m unittest discover -s tests -p test_viewer_apps.py."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from verify_viewer_apps import check_apps, verify_site


class ViewerAppsTests(unittest.TestCase):
    def setUp(self):
        self.apps = ['turnover', 'kiri-moto', 'mesh-tool']
        self.profile = {'apps': self.apps}
        self.registry = {'apps': [{'id': 'turnover'}, {'id': 'grid-tools'}]}

    def check(self, apps, **kwargs):
        return check_apps({'apps': apps}, self.profile, self.profile, self.registry, **kwargs)

    def test_one_package_can_have_two_launchers(self):
        self.assertEqual(self.check(self.apps), {'launchers': 3, 'bundles': 2})

    def test_missing_turnover(self):
        with self.assertRaisesRegex(ValueError, 'turnover'):
            self.check(self.apps[1:])

    def test_same_count_wrong_ids(self):
        with self.assertRaisesRegex(ValueError, 'turnover'):
            self.check(['other', *self.apps[1:]])

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            self.check(self.apps + ['turnover'])

    def test_missing_bundle(self):
        self.registry['apps'].pop()
        with self.assertRaisesRegex(ValueError, 'grid-tools'):
            self.check(self.apps)

    def test_cad_modeler_uses_acad(self):
        menu = {'apps': ['jsketcher']}
        packages = {'apps': [{'id': 'jsketcher'}]}
        record = dict(id='jsketcher', path=['CAD','CAD Modeler'], guest=True, source='apps/jsketcher')
        with self.assertRaisesRegex(ValueError, 'apps/acad'):
            check_apps(menu, menu, menu, packages, {'apps': [record]})
        record['source'] = 'apps/acad'
        self.assertEqual(check_apps(menu, menu, menu, packages, {'apps': [record]})['launchers'], 1)

    def test_motion_tool_is_a_package_without_a_menu_entry(self):
        apps = {'apps': ['motion-studio'], 'backgroundTools': ['ffmpeg']}
        catalog = {'apps': [{'id': 'motion-studio'}, {'id': 'ffmpeg'}]}
        self.assertEqual(check_apps(apps, apps, apps, catalog), {'launchers': 1, 'bundles': 2})
        with self.assertRaises(ValueError):
            check_apps(apps, apps, apps, {'apps': catalog['apps'][:1]})
        with self.assertRaises(ValueError):
            check_apps(apps, apps, {'apps': apps['apps']}, catalog)
        for invalid in ([], ['ffmpeg', 'other'], ['other']):
            changed = dict(apps, backgroundTools=invalid)
            with self.assertRaises(ValueError):
                check_apps(changed, changed, changed, catalog)

    def test_stale_catalog(self):
        with self.assertRaisesRegex(ValueError, 'Catalog'):
            self.check(self.apps, catalog={'apps': [{'id': 'turnover'}]})

    def test_hashed_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rows = []
            for name, doc in [('viewer-profile.json', self.profile), ('viewer-build.json', self.profile),
                              ('assets/desktop/apps.json', self.registry)]:
                data = json.dumps(doc).encode()
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes(data)
                rows.append(dict(path=name, bytes=len(data), sha256=sha256(data).hexdigest()))
            (root / 'viewer-release.json').write_text(json.dumps(dict(self.profile, files=rows)))
            self.assertEqual(verify_site(root)['launchers'], 3)
            (root / 'viewer-profile.json').write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError, 'digest'):
                verify_site(root)
