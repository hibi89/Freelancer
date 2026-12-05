import json
from pathlib import Path
import tempfile
import unittest
from scripts.license_inventory import inventory, write_inventory, OUTPUT


class LicenseInventoryTests(unittest.TestCase):
    def test_real_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            npm = root / 'runtime/lighthouse/node_modules/@example/tool'
            npm.mkdir(parents=True)
            (npm / 'package.json').write_text('{"name":"@example/tool","version":"1.2.3","license":"MIT"}')
            (npm / 'LICENSE').write_text('license text')
            child = npm / 'node_modules/child'
            child.mkdir(parents=True)
            (child / 'package.json').write_text('{"name":"child","version":"2.0.0"}')
            py = root / '_internal/example-1.dist-info'
            py.mkdir(parents=True)
            (py / 'METADATA').write_text('Name: example\nVersion: 1\nLicense-Expression: Apache-2.0\n\n')
            (py / 'licenses').mkdir()
            (py / 'licenses/LICENSE.txt').write_text('python license')
            node = root / 'runtime/node'
            node.mkdir(parents=True)
            (node / 'LICENSE').write_text('node license')
            summary = write_inventory(root)
            self.assertEqual(summary['package_count'], 3)
            self.assertEqual(summary['notice_count'], 3)
            data = json.loads((root / OUTPUT).read_text())
            rows = {row['name']: row for row in data['packages']}
            self.assertEqual(rows['example']['declared_license'], 'Apache-2.0')
            self.assertEqual(len(rows['@example/tool']['notice_paths']), 1)
            self.assertEqual(rows['child']['notice_paths'], [])
            self.assertEqual(data['rights_status'], 'UNASSESSED')
            self.assertFalse(data['release_approved'])
            self.assertTrue(data['components']['node']['present'])
            self.assertFalse(data['components']['chromium']['present'])
            with self.assertRaises(FileExistsError):
                write_inventory(root)

    def test_bad_metadata_is_not_approval(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / 'node_modules/bad'
            p.mkdir(parents=True)
            (p / 'package.json').write_text('[]')
            data = inventory(root)
            self.assertEqual(data['packages'], [])
            self.assertTrue(any(x['reason'] == 'PACKAGE_METADATA_INVALID' for x in data['issues']))
            self.assertFalse(data['release_approved'])

    def test_link_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'file').touch()
            try:
                (root / 'LICENSE').symlink_to(root / 'file')
            except OSError:
                self.skipTest('symlink unavailable')
            with self.assertRaisesRegex(ValueError, 'LICENSE_LINK_DENIED'):
                inventory(root)

    def test_external_browser_is_not_bundled_notice_or_rights_approval(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root/'runtime/node'
            p.mkdir(parents=True)
            (p/'LICENSE').write_text('node license')
            data = inventory(root, installed_chrome=True)
            self.assertEqual(data['components']['chromium']['supply'], 'EXTERNAL_CUSTOMER_INSTALL')
            self.assertFalse(data['components']['chromium']['present'])
            self.assertEqual(data['rights_status'], 'UNASSESSED')
            self.assertFalse(data['release_approved'])
            self.assertFalse(any(x.get('component') == 'chromium' for x in data['issues']))
            (root/'chrome.exe').write_bytes(b'fixture')
            with self.assertRaisesRegex(ValueError, 'INSTALLED_CHROME_BUNDLE_CONTAINS_BROWSER'):
                inventory(root, installed_chrome=True)
