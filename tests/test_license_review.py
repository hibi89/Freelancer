import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from scripts.license_inventory import inventory, main, OUTPUT


class LicenseReviewTests(unittest.TestCase):
    def test_missing_and_blank_notice_exposes_exact_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / 'runtime/lighthouse/node_modules/@example/tool'
            p.mkdir(parents=True)
            (p/'package.json').write_text('{"name":"@example/tool","version":"1.2.3","license":"MIT"}')
            (p/'LICENSE').write_text(' \n')
            data = inventory(root)
            self.assertEqual(data['notices'], [])
            missing = next(x for x in data['issues'] if x['reason']=='PACKAGE_NOTICE_NOT_LOCATED')
            self.assertEqual((missing['name'], missing['version'], missing['declared_license']), ('@example/tool','1.2.3','MIT'))
            self.assertTrue(any(x['reason']=='NOTICE_EMPTY' for x in data['issues']))
            self.assertFalse(data['release_approved'])

    def test_read_only_cli_does_not_change_existing_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            marker = root / OUTPUT
            marker.write_bytes(b'original')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(['--bundle', str(root)])
            self.assertEqual(code, 2)
            self.assertEqual(marker.read_bytes(), b'original')
            result = json.loads(output.getvalue())
            self.assertEqual(result['rights_status'], 'UNASSESSED')
            self.assertEqual(result['notices'], [])

    def test_no_issues_is_not_release_approval(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for component in ('node', 'chromium'):
                p = root/'runtime'/component
                p.mkdir(parents=True)
                (p/'LICENSE').write_text('fixture notice')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(['--bundle', str(root)])
            self.assertEqual(code, 0)
            result = json.loads(output.getvalue())
            self.assertEqual(result['issues'], [])
            self.assertEqual(result['rights_status'], 'UNASSESSED')
            self.assertFalse(result['release_approved'])
