import os
import shutil
import unittest
from ax_web_inspector.browser import FixtureResource, BrowserHold, observe_fixture
from ax_web_inspector.scope import ScanPlan, ScopeError


class BrowserTests(unittest.TestCase):
    def test_live_hold(self):
        with self.assertRaisesRegex(BrowserHold, 'LIVE_BROWSER_EGRESS_NOT_VERIFIED'):
            observe_fixture(ScanPlan('https://example.com/', True, True), {})

    def test_fixture_scope(self):
        plan = ScanPlan('https://fixture.test/', True, True)
        with self.assertRaises(ScopeError):
            observe_fixture(plan, {'https://other.test/': FixtureResource(b'x')})

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'), 'Chromium executable not available')
    def test_actual_browser(self):
        plan = ScanPlan('https://fixture.test/', True, True)
        resources = {
            plan.start: FixtureResource(b'<html><head><title>Fixture</title></head><body><h1>Test</h1><div style="width:700px">overflow</div><a href="/missing">Link</a><img src="data:image/png;base64,AAAA"><script>throw new Error("fixture")</script></body></html>'),
        }
        rows = observe_fixture(plan, resources, executable_path=os.environ.get('AX_CHROMIUM') or shutil.which('chromium'))
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row.outcome, 'OBSERVED_FIXTURE')
            self.assertIsNone(row.status)
            self.assertEqual(row.page_errors, 1)
            self.assertEqual(row.http_errors, ())
            self.assertEqual(row.dom['broken_images'], 1)
            self.assertEqual(row.dom['missing_alt'], 1)
            self.assertEqual(row.dom['h1_count'], 1)
            self.assertTrue(row.dom['title_present'])
        self.assertGreater(rows[1].dom['horizontal_overflow_px'], 0)
        self.assertEqual(rows[0].dom['horizontal_overflow_px'], 0)

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'), 'Chromium executable not available')
    def test_cancel(self):
        plan = ScanPlan('https://fixture.test/', True, True)
        resources = {plan.start: FixtureResource(b'<h1>cancel fixture</h1>')}
        executable = os.environ.get('AX_CHROMIUM') or shutil.which('chromium')
        self.assertEqual(observe_fixture(plan, resources, executable_path=executable, cancelled=lambda: True), ())

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'), 'Chromium executable not available')
    def test_actual_ui_candidates(self):
        from ax_web_inspector.checks.ui import ui_findings
        plan = ScanPlan('https://fixture.test/', True, True)
        body = b'<html><body><button style="width:12px;height:12px;padding:0"></button><input><label for="named">Name</label><input id="named"><button aria-label="Save">S</button></body></html>'
        rows = observe_fixture(plan, {plan.start:FixtureResource(body)}, executable_path=os.environ.get('AX_CHROMIUM') or shutil.which('chromium'))
        for observation in rows:
            findings = {f.rule:f for f in ui_findings(observation)}
            self.assertGreaterEqual(findings['small_control_candidates'].count,1)
            self.assertEqual(findings['unnamed_field_candidates'].count,1)
            self.assertEqual(findings['unnamed_button_candidates'].count,1)
            self.assertEqual(findings['missing_document_language'].count,1)
