import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from scripts import chromium_notice_stage as stage


class ChromiumSourceNoticeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'chromium'
        self.source = Path(temp.name) / 'notices'
        self.root.mkdir(); self.source.mkdir()
        for name in ('chrome.exe', 'chrome.dll'):
            (self.root / name).write_bytes(b'MZ fixture')
        evidence = Path(__file__).resolve().parents[1] / 'docs/audits/evidence/20261205/chromium-158-source/chromium.LICENSE'
        self.raw = evidence.read_bytes()
        shutil.copyfile(evidence, self.source / 'chromium.LICENSE')
        p = patch.object(stage, 'windows_file_version', return_value=stage.SOURCE_VERSION)
        p.start(); self.addCleanup(p.stop)

    def test_exact_upstream_source_bytes(self):
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), stage.SOURCE_NOTICE_SHA256)
        git_blob = b'blob ' + str(len(self.raw)).encode('ascii') + b'\0' + self.raw
        self.assertEqual(hashlib.sha1(git_blob).hexdigest(), stage.SOURCE_GIT_BLOB)

    def test_validate_stage_and_repeat_without_binary_rights(self):
        result = stage.stage_chromium_notice(self.root, self.source, validate_only=True)
        self.assertFalse(result['copied'])
        self.assertFalse((self.root / stage.SOURCE_NOTICE_NAME).exists())
        result = stage.stage_chromium_notice(self.root, self.source)
        self.assertTrue(result['copied'])
        self.assertEqual(result['notice_scope'], 'CHROMIUM_SOURCE_ONLY')
        self.assertEqual(result['distribution_notice_status'], 'UNASSESSED')
        self.assertEqual(result['rights_status'], 'UNASSESSED')
        self.assertEqual((self.root / stage.SOURCE_NOTICE_NAME).read_bytes(), self.raw)
        self.assertFalse((self.root / 'LICENSE').exists())
        self.assertFalse(stage.stage_chromium_notice(self.root, self.source)['copied'])

    def test_wrong_dll_version_and_missing_dll(self):
        with patch.object(stage, 'windows_file_version', side_effect=[stage.SOURCE_VERSION, stage.VERSION]):
            with self.assertRaisesRegex(ValueError, 'VERSION_MISMATCH'):
                stage.stage_chromium_notice(self.root, self.source)
        (self.root / 'chrome.dll').unlink()
        with self.assertRaises(OSError):
            stage.stage_chromium_notice(self.root, self.source)
        self.assertFalse((self.root / stage.SOURCE_NOTICE_NAME).exists())

    def test_conflicts_and_tampering_preserve_existing(self):
        target = self.root / stage.SOURCE_NOTICE_NAME
        target.write_bytes(b'original')
        with self.assertRaisesRegex(ValueError, 'EXISTING_CONFLICT'):
            stage.stage_chromium_notice(self.root, self.source)
        self.assertEqual(target.read_bytes(), b'original')
        (self.source / 'chromium.LICENSE').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'HASH_MISMATCH'):
            stage.stage_chromium_notice(self.root, self.source)
        self.assertEqual(target.read_bytes(), b'original')

    def test_legacy_stage_preserves_legacy_contract(self):
        with patch.object(stage, 'windows_file_version', return_value=stage.VERSION):
            result = stage.stage_chromium_notice(self.root, self.source)
        self.assertEqual(result['notice_scope'], 'LEGACY_PINNED_NOTICE')
        self.assertEqual(result['rights_status'], 'UNASSESSED')
        self.assertEqual((self.root / 'LICENSE').read_bytes(), self.raw)
        self.assertFalse((self.root / stage.SOURCE_NOTICE_NAME).exists())
