import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import customer_guide_stage as stage


class CustomerGuideTests(unittest.TestCase):
    def test_original_bytes_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / 'source.txt'
            raw = '설치 안내\n'.encode('utf-8')
            source.write_bytes(raw)
            bundle = root / 'bundle'
            bundle.mkdir()
            with patch.object(stage, 'GUIDE', source):
                result = stage.stage_customer_guide(bundle)
                self.assertEqual(result['sha256'], hashlib.sha256(raw).hexdigest())
                self.assertEqual((bundle / stage.FILENAME).read_bytes(), raw)
                with self.assertRaises(FileExistsError):
                    stage.stage_customer_guide(bundle)
                self.assertEqual(source.read_bytes(), raw)

    def test_reject_empty_or_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / 'source.txt'
            bundle = root / 'bundle'
            bundle.mkdir()
            with patch.object(stage, 'GUIDE', source):
                source.write_bytes(b'')
                with self.assertRaisesRegex(ValueError, 'CUSTOMER_GUIDE_INVALID'):
                    stage.stage_customer_guide(bundle)
                source.write_bytes(b'\xff')
                with self.assertRaises(UnicodeError):
                    stage.stage_customer_guide(bundle)
                self.assertFalse((bundle / stage.FILENAME).exists())
