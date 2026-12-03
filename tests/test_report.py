import hashlib
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ax_web_inspector.report import export_report, render_html
from ax_web_inspector.orchestrator import inspect_fixture, summarize
from ax_web_inspector.scope import ScanPlan, ScopeError
from ax_web_inspector.browser import FixtureResource


class ReportTests(unittest.TestCase):
    def result(self):
        return summarize('PREMIUM',ScanPlan('https://fixture.test/',True,True),{},[])

    def test_invalid_row_rejected(self):
        r=self.result()
        r['findings'][0]['rule']='<script>bad</script>'
        with self.assertRaises(ScopeError): render_html(r)

    def test_export_failure_explicit(self):
        with tempfile.TemporaryDirectory() as d, patch('ax_web_inspector.report._pdf',side_effect=RuntimeError('fixture')):
            old=Path(d)/'index.html';old.write_text('keep')
            run,manifest=export_report(self.result(),d)
            self.assertEqual(old.read_text(),'keep')
            self.assertEqual(manifest['status'],'REPORT_EXPORT_FAILED')
            self.assertTrue((run/'manifest.json').is_file())

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'),'Chromium missing')
    def test_actual_pdf_and_html(self):
        plan=ScanPlan('https://fixture.test/',True,True)
        exe=os.environ.get('AX_CHROMIUM') or shutil.which('chromium')
        r=inspect_fixture('PREMIUM',plan,{plan.start:FixtureResource(b'<h1>fixture</h1>')},executable_path=exe)
        with tempfile.TemporaryDirectory() as d:
            run,manifest=export_report(r,d,executable_path=exe)
            self.assertEqual(manifest['status'],'PARTIAL_SYNTHETIC_REPORT_SAVED')
            self.assertEqual((run/'report.pdf').read_bytes()[:5],b'%PDF-')
            self.assertIn('합성 검증 전용',(run/'index.html').read_text(encoding='utf-8'))
            for name,digest in manifest['files'].items():
                self.assertEqual(hashlib.sha256((run/name).read_bytes()).hexdigest(),digest)
            self.assertFalse(manifest['sale_approved'])
