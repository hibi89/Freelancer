"""Persistent report index and integrity checks against the actual report contract."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ax_web_inspector import gui_web_history as h
from ax_web_inspector.scope import ScopeError


class HistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.run_id = 'axwi-' + 'a'*32
        self.path = self.root / self.run_id
        self.path.mkdir()
        self.result = dict(schema_version=1, package='STANDARD', mode='SYNTHETIC_ONLY',
                           status='PARTIAL', score=None, page_count=1, findings=[], edges=[])
        (self.path/'result.json').write_text(json.dumps(self.result), encoding='utf-8')
        (self.path/'index.html').write_text('fixture', encoding='utf-8')
        (self.path/'report.pdf').write_bytes(b'fixture')
        self.manifest = dict(manifest_version=1, sale_approved=False, package='STANDARD',
                             mode='SYNTHETIC_ONLY', status='PARTIAL_SYNTHETIC_REPORT_SAVED',
                             files={k: hashlib.sha256((self.path/k).read_bytes()).hexdigest()
                                    for k in ('index.html','report.pdf','result.json')})
        self.write_manifest()

    def write_manifest(self):
        (self.path/'manifest.json').write_text(json.dumps(self.manifest), encoding='utf-8')

    def test_list_reopen_tamper(self):
        self.assertEqual(h.list_reports(self.root)['records'][0]['integrity'], 'UNVERIFIED')
        folder, result = h.verified_report(self.root, self.run_id)
        self.assertEqual(folder, self.path.resolve())
        self.assertEqual(result['package'], 'STANDARD')
        (self.path/'index.html').write_text('modified', encoding='utf-8')
        with self.assertRaises(ScopeError):
            h.verified_report(self.root, self.run_id)

    def test_path_profile_limit(self):
        with self.assertRaises(ScopeError):
            h.verified_report(self.root, '../other')
        with patch.object(h, 'allowed_packages', return_value=('DELUXE',)):
            self.assertEqual(h.list_reports(self.root)['records'], [])
            with self.assertRaises(ScopeError):
                h.verified_report(self.root, self.run_id)
        with patch.object(h, 'MAX_ENTRIES', 0):
            self.assertTrue(h.list_reports(self.root)['limited'])

    def test_manifest_result_mismatch(self):
        self.manifest['mode'] = 'SCOPED_HTTP_PARTIAL'
        self.manifest['status'] = 'PARTIAL_HTTP_REPORT_SAVED'
        self.write_manifest()
        with self.assertRaises(ScopeError):
            h.verified_report(self.root, self.run_id)

    def test_result_changed_after_folder_check(self):
        original = h.report_folder

        def replace_after_check(*args, **kwargs):
            verified = original(*args, **kwargs)
            self.assertIsNotNone(verified)
            (self.path/'result.json').write_text(json.dumps(self.result) + '\n', encoding='utf-8')
            return verified

        with patch.object(h, 'report_folder', side_effect=replace_after_check):
            with self.assertRaisesRegex(ScopeError, 'REPORT_NOT_VERIFIED'):
                h.verified_report(self.root, self.run_id)

    def test_manifest_swap_before_hash_check(self):
        original = h.report_folder

        def replace_before_check(*args, **kwargs):
            (self.path/'report.pdf').write_bytes(b'replacement')
            self.manifest['files']['report.pdf'] = hashlib.sha256(b'replacement').hexdigest()
            self.write_manifest()
            return original(*args, **kwargs)

        with patch.object(h, 'report_folder', side_effect=replace_before_check):
            with self.assertRaisesRegex(ScopeError, 'REPORT_NOT_VERIFIED'):
                h.verified_report(self.root, self.run_id)
