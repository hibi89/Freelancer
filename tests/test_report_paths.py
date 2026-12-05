import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ax_web_inspector.report_paths import local_directory, read_report_bytes, report_digest, checked_file
from ax_web_inspector.scope import ScopeError


class ReportPathsTests(unittest.TestCase):
    def test_shared_directory_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            self.assertEqual(local_directory(root), root)
            for value in ('relative', '', None, root / 'missing'):
                with self.assertRaisesRegex(ScopeError, 'OUTPUT_PARENT_INVALID'):
                    local_directory(value)
            file = root / 'file'
            file.write_bytes(b'fixture')
            with self.assertRaises(ScopeError):
                local_directory(file)
            with patch('ax_web_inspector.report_paths._check_drive', side_effect=ScopeError('OUTPUT_PARENT_INVALID')):
                with self.assertRaises(ScopeError):
                    local_directory(root)
            self.assertEqual(local_directory(Path('.'), allow_relative=True), Path.cwd().resolve())

    def test_checked_bytes_and_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'result.json'
            file.write_bytes(b'fixture')
            self.assertEqual(read_report_bytes(file, 7), b'fixture')
            self.assertEqual(report_digest(file), hashlib.sha256(b'fixture').hexdigest())
            with self.assertRaises(ValueError):
                read_report_bytes(file, 6)
            file.write_bytes(b'')
            with self.assertRaises(ValueError):
                report_digest(file)

    def test_identity_change_during_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'result.json'
            file.write_bytes(b'fixture')
            with self.assertRaisesRegex(ValueError, 'REPORT_FILE_CHANGED'):
                with checked_file(file, 100) as (source, _):
                    self.assertEqual(source.read(), b'fixture')
                    file.write_bytes(b'changed content')

    def test_symlink_not_followed(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'result.json'
            file.write_bytes(b'fixture')
            link = Path(tmp) / 'link'
            try:
                link.symlink_to(file)
            except OSError:
                self.skipTest('symlink unavailable')
            with self.assertRaises(ValueError):
                read_report_bytes(link, 100)

    @unittest.skipUnless(os.name == 'nt', 'Windows drive contract')
    def test_windows_unc_denied_without_resolution(self):
        with patch.object(Path, 'resolve', side_effect=AssertionError('UNC must not resolve')):
            with self.assertRaises(ScopeError):
                local_directory(r'\\example.invalid\share', allow_relative=True)
