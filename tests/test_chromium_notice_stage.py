import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import chromium_notice_stage as stage


class ChromiumNoticeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'chromium'
        self.source = Path(temp.name) / 'notices'
        self.root.mkdir(); self.source.mkdir()
        (self.root / 'chrome.exe').write_bytes(b'MZ')
        self.raw = b'fixture notice'
        (self.source / 'chromium.LICENSE').write_bytes(self.raw)
        for name, value in [('NOTICE_SHA256', hashlib.sha256(self.raw).hexdigest()),
                            ('windows_file_version', lambda path: stage.VERSION)]:
            p = patch.object(stage, name, value)
            p.start(); self.addCleanup(p.stop)

    def test_validate_only_does_not_write_source(self):
        self.assertFalse(stage.stage_chromium_notice(self.root, self.source, validate_only=True)['copied'])
        self.assertFalse((self.root / 'LICENSE').exists())
        (self.source / 'chromium.LICENSE').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'HASH_MISMATCH'):
            stage.stage_chromium_notice(self.root, self.source, validate_only=True)

    def test_stage_and_repeat(self):
        self.assertTrue(stage.stage_chromium_notice(self.root, self.source)['copied'])
        self.assertFalse(stage.stage_chromium_notice(self.root, self.source)['copied'])
        self.assertEqual((self.root / 'LICENSE').read_bytes(), self.raw)

    def test_wrong_version(self):
        with patch.object(stage, 'windows_file_version', return_value=(1, 2, 3, 4)):
            with self.assertRaisesRegex(ValueError, 'VERSION_MISMATCH'):
                stage.stage_chromium_notice(self.root, self.source)
        self.assertFalse((self.root / 'LICENSE').exists())

    def test_wrong_hash(self):
        (self.source / 'chromium.LICENSE').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'HASH_MISMATCH'):
            stage.stage_chromium_notice(self.root, self.source)
        self.assertFalse((self.root / 'LICENSE').exists())

    def test_existing_conflict(self):
        target = self.root / 'LICENSE'
        target.write_bytes(b'original')
        with self.assertRaisesRegex(ValueError, 'EXISTING_CONFLICT'):
            stage.stage_chromium_notice(self.root, self.source)
        self.assertEqual(target.read_bytes(), b'original')

    def test_symlink_rejected(self):
        target = self.root / 'LICENSE'
        try:
            target.symlink_to(self.source / 'chromium.LICENSE')
        except OSError:
            self.skipTest('symlink unavailable')
        with self.assertRaisesRegex(ValueError, 'PATH_INVALID'):
            stage.stage_chromium_notice(self.root, self.source)
        self.assertTrue(target.is_symlink())


if __name__ == '__main__':
    unittest.main()
