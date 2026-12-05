import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ax_web_inspector import gui_actions
from ax_web_inspector.gui_actions import report_folder, FILES

STATUS = 'PARTIAL_SYNTHETIC_BROWSER_REPORT_SAVED'


class ReportIntegrityTests(unittest.TestCase):
    def fixture(self, parent):
        run = Path(parent) / ('axwi-' + 'b'*32)
        run.mkdir()
        files = {}
        for name in FILES:
            raw = ('fixture ' + name).encode()
            (run/name).write_bytes(raw)
            files[name] = hashlib.sha256(raw).hexdigest()
        (run/'manifest.json').write_text(json.dumps(dict(status=STATUS, sale_approved=False, files=files)))
        return run

    def test_actual_hashes_and_changed_file(self):
        with tempfile.TemporaryDirectory() as d:
            run = self.fixture(d)
            self.assertEqual(report_folder(run, d, STATUS), run.resolve())
            (run/'index.html').write_bytes(b'changed')
            self.assertIsNone(report_folder(run, d, STATUS))

    def test_missing_and_malformed_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            run = self.fixture(d)
            (run/'manifest.json').write_text('[]')
            self.assertIsNone(report_folder(run, d, STATUS))

    def test_report_file_link_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            run = self.fixture(d)
            original = run/'report.pdf'
            other = Path(d)/'same.pdf'
            original.rename(other)
            try:
                original.symlink_to(other)
            except OSError:
                self.skipTest('symlink unavailable')
            self.assertIsNone(report_folder(run, d, STATUS))

    def test_manifest_changed_during_hash_check(self):
        with tempfile.TemporaryDirectory() as d:
            run = self.fixture(d)
            original = gui_actions._report_digest

            def change_manifest(path):
                digest = original(path)
                manifest = run/'manifest.json'
                data = json.loads(manifest.read_text())
                data['changed'] = True
                manifest.write_text(json.dumps(data))
                return digest

            with patch.object(gui_actions, '_report_digest', side_effect=change_manifest):
                self.assertIsNone(report_folder(run, d, STATUS))
