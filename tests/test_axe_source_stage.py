import base64
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from scripts import axe_source_stage as stage


class AxeSourceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.modules = self.root / 'runtime/lighthouse/node_modules'
        self.package = self.modules / 'axe-core'
        self.package.mkdir(parents=True)
        (self.package / 'package.json').write_text(json.dumps({'name': 'axe-core', 'version': stage.VERSION, 'license': 'MPL-2.0'}))
        (self.package / 'axe.js').write_bytes(b'fixture')
        (self.package / 'LICENSE').write_bytes(b'MPL fixture')

    def archive(self, omit=None):
        path = self.root / 'axe.tgz'
        with tarfile.open(path, 'w:gz') as tar:
            for file in self.package.iterdir():
                if file.name != omit:
                    tar.add(file, arcname='package/' + file.name)
        return path, 'sha512-' + base64.b64encode(hashlib.sha512(path.read_bytes()).digest()).decode('ascii')

    def test_notice_is_separate_and_not_rights_approval(self):
        before = stage.prepare_axe_source(self.modules)
        self.assertEqual(before['npm_archive_status'], 'NOT_RUN')
        result = stage.stage_axe_source(self.root, before)
        self.assertIn(stage.SOURCE, (self.root / stage.NOTICE).read_text())
        self.assertEqual(result['source_correspondence'], 'UNASSESSED')
        self.assertEqual((self.package / 'LICENSE').read_bytes(), b'MPL fixture')
        with self.assertRaises(FileExistsError):
            stage.stage_axe_source(self.root, before)

    def test_tarball_verified_and_copied_package_checked(self):
        path, digest = self.archive()
        with patch.object(stage, 'INTEGRITY', digest):
            before = stage.prepare_axe_source(self.modules, path)
            self.assertEqual(before['npm_archive_status'], 'MATCHED')
            (self.package / 'axe.js').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'AXE_SOURCE_PACKAGE_CHANGED'):
                stage.stage_axe_source(self.root, before)
            with self.assertRaisesRegex(ValueError, 'AXE_TARBALL_PACKAGE_MISMATCH'):
                stage.prepare_axe_source(self.modules, path)

    def test_wrong_archive_digest_and_missing_member(self):
        path, digest = self.archive(omit='axe.js')
        with self.assertRaisesRegex(ValueError, 'AXE_TARBALL_INTEGRITY_MISMATCH'):
            stage.prepare_axe_source(self.modules, path)
        with patch.object(stage, 'INTEGRITY', digest):
            with self.assertRaisesRegex(ValueError, 'AXE_TARBALL_PACKAGE_MISMATCH'):
                stage.prepare_axe_source(self.modules, path)

    def test_unreviewed_version_no_notice(self):
        (self.package / 'package.json').write_text('{"name":"axe-core","version":"0.0.0","license":"MPL-2.0"}')
        before = stage.prepare_axe_source(self.modules)
        self.assertEqual(stage.stage_axe_source(self.root, before)['status'], 'UNREVIEWED_PACKAGE')
        self.assertFalse((self.root / stage.NOTICE).exists())
        with self.assertRaisesRegex(ValueError, 'AXE_SOURCE_VERSION_UNREVIEWED'):
            stage.prepare_axe_source(self.modules, self.root / 'unknown.tgz')
