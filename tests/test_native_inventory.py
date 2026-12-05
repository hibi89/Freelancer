import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import native_inventory as n


class NativeInventoryTests(unittest.TestCase):
    def put(self, root, name, raw=b'fixture'):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return path

    def test_real_files_hashes_roles_and_missing_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name in ('runtime/chromium/chrome.exe', 'runtime/chromium/chrome.dll',
                         'runtime/node/node.exe', '_internal/playwright/driver/node.exe',
                         '_internal/python311.dll', '_internal/libssl-3.dll',
                         '_internal/libcrypto-3.dll', '_internal/assets/font.TTF',
                         '_internal/native.pyd'):
                self.put(root, name)
            self.put(root, 'README.txt')
            data = n.inventory(root)
            self.assertEqual(len(data['files']), 9)
            self.assertEqual({r['role'] for r in data['files']}, set(n.CRITICAL) | {'font_file', 'other_native'})
            self.assertTrue(all(r['sha256'] == hashlib.sha256(b'fixture').hexdigest() for r in data['files']))
            self.assertEqual(len(data['critical_gaps']), len(n.CRITICAL))
            self.assertEqual(data['embedded_pdf_fonts'], 'NOT_RUN')
            self.assertFalse(data['release_approved'])

    def test_duplicate_and_absent_candidates(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.put(root, '_internal/python311.dll')
            self.put(root, 'other/python312.dll')
            gaps = {r['role']:r['reason'] for r in n.inventory(root)['critical_gaps']}
            self.assertEqual(gaps['python_runtime'], 'MULTIPLE_CANDIDATES')
            self.assertEqual(gaps['playwright_node'], 'MISSING')

    def test_cli_read_only_and_exclusive_write(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.put(root, 'app.exe')
            result = n.write_native_inventory(root)
            original = (root/n.OUTPUT).read_bytes()
            self.assertEqual(result['sha256'], hashlib.sha256(original).hexdigest())
            self.assertEqual(result['file_count'], 1)
            with self.assertRaises(FileExistsError):
                n.write_native_inventory(root)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(n.main(['--bundle', d]), 2)
            self.assertEqual((root/n.OUTPUT).read_bytes(), original)
            self.assertFalse(json.loads(output.getvalue())['release_approved'])

    def test_reject_link(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            original = self.put(root, 'original.exe')
            try:
                (root/'alias.exe').symlink_to(original)
            except OSError:
                self.skipTest('symlink unavailable')
            with self.assertRaisesRegex(ValueError, 'BUNDLE_LINK_DENIED'):
                n.inventory(root)

    def test_native_version_is_not_source_or_rights_proof(self):
        # Simulate only the Windows metadata reader; file hash is real.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.put(root, 'runtime/chromium/chrome.exe')
            with patch.object(n, 'os', type('Platform', (), {'name':'nt'})), patch.object(n, 'windows_file_version', return_value=(156,0,8078,4)):
                row = n.inventory(root)['files'][0]
            self.assertEqual(row['version'], '156.0.8078.4')
            self.assertEqual(row['version_status'], 'OBSERVED_PE_RESOURCE')
            self.assertEqual(row['rights_status'], 'UNASSESSED')
            self.assertEqual(row['source_status'], 'UNASSESSED')

    def test_external_browser_check_does_not_confuse_chromium_bidi_library(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.put(root, 'runtime/lighthouse/node_modules/chromium-bidi/lib/index.js')
            self.put(root, 'runtime/lighthouse/node_modules/chromium-bidi/package.json')
            n.reject_bundled_browser(root)
            self.put(root, '_internal/playwright/driver/package/.local-browsers/chromium-1200/chrome-win/chrome.exe')
            with self.assertRaisesRegex(ValueError, 'INSTALLED_CHROME_BUNDLE_CONTAINS_BROWSER'):
                n.reject_bundled_browser(root)
