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



class ReviewedNoticeSourceTests(unittest.TestCase):
    def test_exact_upstream_notices_are_staged_and_inventory_reports_no_npm_gaps(self):
        from scripts.license_inventory import inventory
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            modules = root / 'runtime/lighthouse/node_modules'
            for name, version, filename, dest, digest in stage.NOTICES:
                package = modules / name
                package.mkdir(parents=True)
                (package / 'package.json').write_text(json.dumps({'name': name, 'version': version, 'license': 'MIT' if name == 'speedline-core' else 'Apache-2.0'}))
                self.assertEqual(hashlib.sha256((stage.REVIEWED_NOTICE_DIR / filename).read_bytes()).hexdigest(), digest)
                self.assertFalse((package / dest).exists())
            source = stage.select_notice_source(modules)
            self.assertEqual(source, stage.REVIEWED_NOTICE_DIR)
            self.assertEqual(stage.stage_npm_notices(modules, source, validate_only=True)['copied'], 0)
            self.assertEqual(stage.stage_npm_notices(modules, source)['copied'], 3)
            self.assertEqual(stage.stage_npm_notices(modules, source)['copied'], 0)
            result = inventory(root)
            self.assertEqual(len(result['packages']), 3)
            self.assertFalse(any(x['reason'] == 'PACKAGE_NOTICE_NOT_LOCATED' for x in result['issues']))
            self.assertEqual(result['rights_status'], 'UNASSESSED')
            self.assertFalse(result['release_approved'])
            for name, _, filename, dest, _ in stage.NOTICES:
                self.assertEqual((modules / name / dest).read_bytes(), (source / filename).read_bytes())

    def test_unknown_versions_and_missing_package_do_not_get_reviewed_notices(self):
        with tempfile.TemporaryDirectory() as d:
            modules = Path(d)
            self.assertIsNone(stage.select_notice_source(modules))
            for name, version, _, _, _ in stage.NOTICES:
                package = modules / name
                package.mkdir(parents=True)
                (package / 'package.json').write_text(json.dumps({'name': name, 'version': version}))
            self.assertEqual(stage.select_notice_source(modules), stage.REVIEWED_NOTICE_DIR)
            last = modules / stage.NOTICES[-1][0] / 'package.json'
            last.write_text(json.dumps({'name': stage.NOTICES[-1][0], 'version': '0.0.0'}))
            self.assertIsNone(stage.select_notice_source(modules))
            self.assertEqual(stage.select_notice_source(modules, 'explicit'), Path('explicit'))
            last.write_text('{invalid')
            self.assertIsNone(stage.select_notice_source(modules))


if __name__ == '__main__':
    unittest.main()
