import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import npm_notice_stage as stage


class NoticeStageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.modules, self.source = root / 'modules', root / 'notices'
        self.modules.mkdir(); self.source.mkdir()
        self.spec = tuple((n, v, f, d, hashlib.sha256(n.encode()).hexdigest()) for n, v, f, d, _ in stage.NOTICES)
        self.patcher = patch.object(stage, 'NOTICES', self.spec)
        self.patcher.start(); self.addCleanup(self.patcher.stop)
        for n, v, f, d, _ in self.spec:
            p = self.modules / n; p.mkdir(parents=True)
            (p / 'package.json').write_text(json.dumps({'name': n, 'version': v}))
            (self.source / f).write_bytes(n.encode())

    def test_validate_only_does_not_write_source(self):
        self.assertEqual(stage.stage_npm_notices(self.modules, self.source, validate_only=True)['copied'], 0)
        for n, _, _, d, _ in self.spec:
            self.assertFalse((self.modules / n / d).exists())
        (self.source / self.spec[-1][2]).write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, 'NOTICE_HASH_MISMATCH'):
            stage.stage_npm_notices(self.modules, self.source, validate_only=True)

    def test_copy_and_idempotent(self):
        self.assertEqual(stage.stage_npm_notices(self.modules, self.source)['copied'], 3)
        self.assertEqual(stage.stage_npm_notices(self.modules, self.source)['copied'], 0)
        for n, _, _, d, _ in self.spec:
            self.assertEqual((self.modules / n / d).read_bytes(), n.encode())

    def test_hash_failure_no_partial_copy(self):
        (self.source / self.spec[-1][2]).write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, 'NOTICE_HASH_MISMATCH'):
            stage.stage_npm_notices(self.modules, self.source)
        self.assertFalse((self.modules / self.spec[0][0] / self.spec[0][3]).exists())

    def test_version_failure(self):
        n, _, _, _, _ = self.spec[-1]
        (self.modules / n / 'package.json').write_text(json.dumps({'name': n, 'version': '0'}))
        with self.assertRaisesRegex(ValueError, 'NOTICE_PACKAGE_VERSION_MISMATCH'):
            stage.stage_npm_notices(self.modules, self.source)

    def test_existing_conflict_preserved(self):
        n, _, _, d, _ = self.spec[-1]
        target = self.modules / n / d; target.write_bytes(b'existing')
        with self.assertRaisesRegex(ValueError, 'NOTICE_EXISTING_CONFLICT'):
            stage.stage_npm_notices(self.modules, self.source)
        self.assertEqual(target.read_bytes(), b'existing')


if __name__ == '__main__':
    unittest.main()
