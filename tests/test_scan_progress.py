import contextlib
import io
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from ax_web_inspector.scope import ScanPlan, ScopeError
from ax_web_inspector.static_scan import inspect_http, main


class ScanProgressTests(unittest.TestCase):
    def setUp(self):
        self.plan = ScanPlan('https://fixture.test/', True, True, ('https://fixture.test/next',))
        self.args = ['--development-partial', '--authorized', '--terms-checked', '--package', 'STANDARD', '--url', self.plan.start]

    def test_http_progress_stops_on_denial(self):
        stages = []
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch', side_effect=ScopeError('ROBOTS_DENIED')) as fetch:
            result = inspect_http('STANDARD', self.plan, progress=stages.append)
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(stages, ['HTTP 페이지 1/2 검사 중'])
        self.assertEqual(result['coverage']['received'], 0)
        self.assertNotIn('fixture.test', repr(stages))

    def test_cancel_before_http_has_no_progress(self):
        stages = []
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch') as fetch:
            result = inspect_http('STANDARD', self.plan, cancelled=lambda: True, progress=stages.append)
        fetch.assert_not_called()
        self.assertTrue(result['coverage']['cancelled'])
        self.assertEqual(stages, [])

    def test_cli_missing_runtime_precedes_http(self):
        with tempfile.TemporaryDirectory() as d, patch('ax_web_inspector.gui.preflight', side_effect=ScopeError('CHROMIUM_RUNTIME_MISSING')), patch('ax_web_inspector.static_scan.inspect_http') as scan, contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(self.args + ['--output', d]), 2)
            scan.assert_not_called()
            self.assertIn('CHROMIUM_RUNTIME_MISSING', out.getvalue())

    def test_cli_reuses_preflight_for_browser_and_report(self):
        with tempfile.TemporaryDirectory() as d, patch('ax_web_inspector.gui.preflight', return_value='local-chromium') as pre, patch('ax_web_inspector.static_scan.inspect_browser', return_value={}) as scan, patch('ax_web_inspector.report.export_report', return_value=(d, {'status':'PARTIAL_BROWSER_REPORT_SAVED'})) as export, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(self.args + ['--browser', '--output', d]), 2)
            pre.assert_called_once()
            self.assertEqual(scan.call_args.kwargs['executable_path'], 'local-chromium')
            self.assertEqual(export.call_args.kwargs['executable_path'], 'local-chromium')
