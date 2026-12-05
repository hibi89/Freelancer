import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import node_notice_stage as stage


class NodeNoticeStageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.runtime = root / 'runtime'
        self.runtime.mkdir()
        self.node = self.runtime / 'node.exe'
        self.node.write_bytes(b'node fixture')
        self.source = root / 'source.LICENSE'
        self.source.write_bytes(b'notice fixture\n')
        self.digest = hashlib.sha256(self.node.read_bytes()).hexdigest()
        p = patch.multiple(stage, NODE_SHA256=self.digest, NOTICE_SOURCE=self.source,
                           NOTICE_SHA256=hashlib.sha256(self.source.read_bytes()).hexdigest())
        p.start()
        self.addCleanup(p.stop)
        self.target = self.runtime / stage.NOTICE_NAME

    def test_preflight_copy_idempotent_and_preserve_existing_license(self):
        other = self.runtime / 'LICENSE'
        other.write_bytes(b'existing upstream notice')
        result = stage.stage_node_notice(self.node, validate_only=True)
        self.assertFalse(self.target.exists())
        self.assertFalse(result['copied'])
        result = stage.stage_node_notice(self.node, expected_binary_sha256=result['binary_sha256'])
        self.assertTrue(result['copied'])
        self.assertEqual(self.target.read_bytes(), self.source.read_bytes())
        self.assertEqual(other.read_bytes(), b'existing upstream notice')
        self.assertFalse(stage.stage_node_notice(self.node)['copied'])
        self.assertEqual(result['rights_status'], 'UNASSESSED')
        self.assertEqual(result['distribution_notice_status'], 'UNASSESSED')

    def test_unknown_binary_and_changed_copy(self):
        self.node.write_bytes(b'other version')
        result = stage.stage_node_notice(self.node)
        self.assertEqual(result['status'], 'UNREVIEWED_BINARY')
        self.assertFalse(self.target.exists())
        with self.assertRaisesRegex(ValueError, 'NODE_NOTICE_BINARY_CHANGED'):
            stage.stage_node_notice(self.node, expected_binary_sha256=self.digest)

    def test_tampered_source_fails_before_copy(self):
        self.source.write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, 'NODE_NOTICE_HASH_MISMATCH'):
            stage.stage_node_notice(self.node, validate_only=True)
        self.assertFalse(self.target.exists())

    def test_conflicting_notice_is_never_replaced(self):
        self.target.write_bytes(b'original')
        with self.assertRaisesRegex(ValueError, 'NODE_NOTICE_EXISTING_CONFLICT'):
            stage.stage_node_notice(self.node)
        self.assertEqual(self.target.read_bytes(), b'original')
