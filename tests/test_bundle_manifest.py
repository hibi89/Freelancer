import json
from pathlib import Path
import tempfile
import unittest
from scripts.bundle_manifest import check_source, verify_manifest, write_manifest, MANIFEST


class BundleManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'runtime').mkdir()
        (self.root / 'AX.exe').write_bytes(b'MZfake')
        (self.root / 'runtime' / 'LICENSE').write_bytes(b'license')

    def test_inventory_and_verify(self):
        data = write_manifest(self.root)
        verified = verify_manifest(self.root, expected_sha256=data['sha256'])
        self.assertEqual(verified['file_count'], 2)
        self.assertFalse(verified['release_approved'])
        self.assertEqual(verified['total_bytes'], 13)
        with self.assertRaisesRegex(ValueError, 'BUNDLE_MANIFEST_COLLISION'):
            write_manifest(self.root)

    def test_changed_missing_extra_files(self):
        write_manifest(self.root)
        target = self.root / 'AX.exe'
        target.write_bytes(b'MZedit')
        with self.assertRaisesRegex(ValueError, 'BUNDLE_CONTENT_MISMATCH'):
            verify_manifest(self.root)
        target.unlink()
        with self.assertRaisesRegex(ValueError, 'BUNDLE_CONTENT_MISMATCH'):
            verify_manifest(self.root)
        target.write_bytes(b'MZfake')
        (self.root / 'extra.dll').touch()
        with self.assertRaisesRegex(ValueError, 'BUNDLE_CONTENT_MISMATCH'):
            verify_manifest(self.root)

    def test_manifest_tamper_and_path_traversal(self):
        data = write_manifest(self.root)
        manifest = self.root / MANIFEST
        body = json.loads(manifest.read_text())
        body['files'][0]['path'] = '../private.txt'
        manifest.write_text(json.dumps(body))
        with self.assertRaisesRegex(ValueError, 'BUNDLE_MANIFEST_HASH_MISMATCH'):
            verify_manifest(self.root, expected_sha256=data['sha256'])
        with self.assertRaisesRegex(ValueError, 'BUNDLE_CONTENT_MISMATCH'):
            verify_manifest(self.root)

    def test_symlink_rejection(self):
        try:
            (self.root / 'link').symlink_to(self.root / 'AX.exe')
        except OSError:
            self.skipTest('symlink unavailable')
        with self.assertRaisesRegex(ValueError, 'BUNDLE_LINK_DENIED'):
            check_source(self.root)
        with self.assertRaisesRegex(ValueError, 'BUNDLE_LINK_DENIED'):
            write_manifest(self.root)
        self.assertFalse((self.root / MANIFEST).exists())

    def test_case_collision(self):
        other = self.root / 'ax.exe'
        if other.exists():
            self.skipTest('case-insensitive filesystem')
        other.touch()
        with self.assertRaisesRegex(ValueError, 'BUNDLE_CASE_COLLISION'):
            write_manifest(self.root)
