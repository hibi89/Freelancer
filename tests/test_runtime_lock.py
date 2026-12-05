import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import native_inventory as n
from scripts.runtime_lock import compare_inventory, read_lock, verify_external_inputs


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

    def test_build_inventory_lock_match_and_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            bundle, lock, _ = self.fixture(Path(d))
            original = lock.read_bytes()
            expected = read_lock(lock)
            # Even if the local lock changes after preflight, compare the same snapshot.
            lock.write_text('{}', encoding='utf-8')
            with patch.object(n, 'os', type('Platform', (), {'name':'nt'})), patch.object(n, 'windows_file_version', return_value=(1,2,3,4)):
                summary = n.write_native_inventory(bundle, expected_lock=expected)
                self.assertEqual(summary['runtime_lock']['status'], 'MATCHED')
                self.assertFalse(summary['runtime_lock']['release_approved'])
                evidence = bundle/n.OUTPUT
                self.assertEqual(summary['sha256'], hashlib.sha256(evidence.read_bytes()).hexdigest())
                evidence.unlink()
                (bundle/'runtime/node/node.exe').write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_MISMATCH'):
                    n.write_native_inventory(bundle, expected_lock=expected)
                self.assertEqual(json.loads(evidence.read_bytes())['runtime_lock']['status'], 'MISMATCH')
            self.assertEqual(lock.read_text(encoding='utf-8'), '{}')
            self.assertNotEqual(lock.read_bytes(), original)

    def test_unlocked_development_build_explicitly_not_provided(self):
        with tempfile.TemporaryDirectory() as d:
            bundle, _, _ = self.fixture(Path(d))
            summary = n.write_native_inventory(bundle)
            self.assertEqual(summary['runtime_lock'], {'status':'NOT_PROVIDED'})
            self.assertEqual(summary['security_status'], 'UNASSESSED')

    def test_external_preflight_exact_lock_and_rejections(self):
        with tempfile.TemporaryDirectory() as d:
            bundle, lock, _ = self.fixture(Path(d))
            expected, _ = read_lock(lock)
            chrome, node = bundle/'runtime/chromium', bundle/'runtime/node/node.exe'
            with patch('scripts.runtime_lock.windows_file_version', return_value=(1,2,3,4)) as version:
                verify_external_inputs(expected, chrome, node)
                self.assertEqual(version.call_count, 3)
                node.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_INPUT_MISMATCH'):
                    verify_external_inputs(expected, chrome, node)
                node.write_bytes(b'fixture')
                (chrome/'chrome.dll').unlink()
                with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_INPUT_MISMATCH'):
                    verify_external_inputs(expected, chrome, node)
                (chrome/'chrome.dll').write_bytes(b'fixture')
                version.return_value = (1,2,3,5)
                with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_INPUT_MISMATCH'):
                    verify_external_inputs(expected, chrome, node)
                version.return_value = (1,2,3,4)
                def change(path):
                    path.write_bytes(b'mutated during version read')
                    return (1,2,3,4)
                version.side_effect = change
                with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_INPUT_MISMATCH'):
                    verify_external_inputs(expected, chrome, node)

    def test_external_preflight_does_not_open_lock_supplied_path(self):
        with tempfile.TemporaryDirectory() as d:
            bundle, lock, _ = self.fixture(Path(d))
            expected, _ = read_lock(lock)
            expected['lighthouse_node']['path'] = 'runtime/node/other.exe'
            with patch('scripts.runtime_lock.windows_file_version', return_value=(1,2,3,4)):
                with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_INPUT_MISMATCH'):
                    verify_external_inputs(expected, bundle/'runtime/chromium', bundle/'runtime/node/node.exe')

    def test_installed_chrome_lock_is_separate_and_never_skips_other_roles(self):
        with tempfile.TemporaryDirectory() as d:
            bundle, lock, body = self.fixture(Path(d))
            for filename in ('chrome.exe', 'chrome.dll'):
                (bundle/'runtime/chromium'/filename).unlink()
            body['kind'] = 'EXPECTED_NATIVE_RUNTIME_INSTALLED_CHROME'
            body['files'] = [r for r in body['files'] if r['role'] in n.INSTALLED_CRITICAL]
            lock.write_text(json.dumps(body), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_INVALID'):
                read_lock(lock)
            expected, digest = read_lock(lock, installed_chrome=True)
            with patch.object(n, 'os', type('Platform', (), {'name':'nt'})), patch.object(n, 'windows_file_version', return_value=(1,2,3,4)):
                data = n.inventory(bundle, installed_chrome=True)
                self.assertEqual(data['critical_gaps'], [])
                self.assertEqual(data['external_browser_status'], 'NOT_RUN')
                self.assertEqual(compare_inventory(data, lock)['status'], 'MATCHED')
                self.assertFalse(compare_inventory(data, lock)['release_approved'])
                (bundle/'runtime/node/node.exe').write_bytes(b'changed')
                self.assertEqual(compare_inventory(n.inventory(bundle, installed_chrome=True), lock)['status'], 'MISMATCH')
                surprise = bundle/'_internal/playwright/driver/chrome.exe'
                surprise.write_bytes(b'not allowed')
                with self.assertRaisesRegex(ValueError, 'INSTALLED_CHROME_BUNDLE_CONTAINS_BROWSER'):
                    n.inventory(bundle, installed_chrome=True)
            with patch('scripts.runtime_lock.windows_file_version', return_value=(1,2,3,4)):
                with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_INPUT_MISMATCH'):
                    verify_external_inputs(expected, None, bundle/'runtime/node/node.exe', installed_chrome=True)
