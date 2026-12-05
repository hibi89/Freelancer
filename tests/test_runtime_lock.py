import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import native_inventory as n
from scripts.runtime_lock import compare_inventory, read_lock


class RuntimeLockTests(unittest.TestCase):
    def fixture(self, root):
        names = ('runtime/chromium/chrome.exe', 'runtime/chromium/chrome.dll',
                 'runtime/node/node.exe', '_internal/playwright/driver/node.exe',
                 '_internal/python311.dll', '_internal/libssl-3.dll', '_internal/libcrypto-3.dll')
        rows = []
        bundle = root/'bundle'
        for name in names:
            p = bundle/name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b'fixture')
            rows.append(dict(role=n.role_for(name), path=name, version='1.2.3.4',
                             sha256=hashlib.sha256(b'fixture').hexdigest()))
        lock = root/'expected.json'
        body = dict(schema=1, kind='EXPECTED_NATIVE_RUNTIME', files=rows)
        lock.write_text(json.dumps(body), encoding='utf-8')
        return bundle, lock, body

    def observe(self, bundle):
        with patch.object(n, 'os', type('Platform', (), {'name':'nt'})), patch.object(n, 'windows_file_version', return_value=(1,2,3,4)):
            return n.inventory(bundle)

    def test_match_is_not_approval(self):
        with tempfile.TemporaryDirectory() as d:
            bundle, lock, _ = self.fixture(Path(d))
            result = compare_inventory(self.observe(bundle), lock)
            self.assertEqual(result['status'], 'MATCHED')
            self.assertEqual(result['lock_sha256'], hashlib.sha256(lock.read_bytes()).hexdigest())
            self.assertEqual(result['security_status'], 'UNASSESSED')
            self.assertEqual(result['rights_status'], 'UNASSESSED')
            self.assertFalse(result['release_approved'])

    def test_changed_binary_and_missing_version_fail(self):
        with tempfile.TemporaryDirectory() as d:
            bundle, lock, _ = self.fixture(Path(d))
            (bundle/'runtime/node/node.exe').write_bytes(b'changed')
            result = compare_inventory(self.observe(bundle), lock)
            self.assertEqual(result['mismatches'], [{'role':'lighthouse_node','reason':'IDENTITY_MISMATCH'}])
            result = compare_inventory(n.inventory(bundle), lock)
            self.assertEqual(result['status'], 'MISMATCH')
            self.assertEqual(len(result['mismatches']), len(n.CRITICAL))

    def test_missing_duplicate_and_path_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            bundle, lock, body = self.fixture(Path(d))
            (bundle/'runtime/chromium/chrome.dll').unlink()
            self.assertEqual(compare_inventory(self.observe(bundle), lock)['mismatches'], [{'role':'chromium_dll','reason':'MISSING'}])
            body['files'][0]['path'] = '../runtime/chromium/chrome.exe'
            lock.write_text(json.dumps(body), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_INVALID'):
                read_lock(lock)
            lock.write_text('{"schema":1,"schema":1}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_INVALID'):
                read_lock(lock)

    def test_cli_expected_lock_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            bundle, lock, _ = self.fixture(Path(d))
            original = lock.read_bytes()
            with patch.object(n, 'os', type('Platform', (), {'name':'nt'})), patch.object(n, 'windows_file_version', return_value=(1,2,3,4)):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(n.main(['--bundle', str(bundle), '--expected-lock', str(lock)]), 0)
                self.assertEqual(json.loads(output.getvalue())['runtime_lock']['status'], 'MATCHED')
                (bundle/'runtime/node/node.exe').write_bytes(b'changed')
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(n.main(['--bundle', str(bundle), '--expected-lock', str(lock)]), 2)
                self.assertEqual(json.loads(output.getvalue())['runtime_lock']['status'], 'MISMATCH')
            self.assertEqual(lock.read_bytes(), original)
            self.assertFalse((bundle/n.OUTPUT).exists())
