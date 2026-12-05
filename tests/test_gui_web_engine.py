"""Actual HTML→production worker→real synthetic engine/report→history, no site access.

Run full lab only with AXWI_TEST_FULL_LAB=1 and approved local runtimes.
No mocks for worker, result validation, report files or history.
"""
from dataclasses import replace
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from ax_web_inspector import gui_web_host as host
from ax_web_inspector.gui_web_asset import read_web_html
from ax_web_inspector.orchestrator import PACKAGES
from ax_web_inspector.orchestrator_profile import allowed_packages
from ax_web_inspector.gui_web_history import verified_report
from ax_web_inspector.scope import ScopeError

CHROMIUM = os.environ.get('AX_CHROMIUM') or shutil.which('chromium')


@unittest.skipUnless(CHROMIUM, 'local Chromium unavailable; set AX_CHROMIUM')
class EngineWebTests(unittest.TestCase):
    def _exercise(self, mode, expected_status):
        from playwright.sync_api import sync_playwright, expect
        with tempfile.TemporaryDirectory() as output, sync_playwright() as pw:
            session = host.Session(output)
            browser = pw.chromium.launch(executable_path=host.preflight(), headless=True)
            try:
                context = browser.new_context(offline=True, service_workers='block', accept_downloads=False)
                context.route('**/*', lambda route: route.abort())
                page = context.new_page()
                errors, requests = [], []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.on('request', lambda request: requests.append(request.url))
                host.attach(page, session)
                page.set_content(read_web_html(), wait_until='load')
                expect(page.locator('#host-status')).to_contain_text('로컬 엔진 연결')
                page.locator('.nav [data-view=scan]').click()
                for package in allowed_packages():
                    with self.subTest(package=package, mode=mode):
                        page.locator('#scan-package').select_option(package)
                        page.locator('#mode').select_option(mode)
                        page.locator('#scan-form button[type=submit]').click()
                        expect(page.locator('#scan-form button[type=submit]')).to_be_enabled(timeout=180000)
                        state = session.poll()
                        self.assertEqual(state['status'], expected_status)
                        self.assertTrue(state['report_ready'])
                        self.assertEqual(state['summary']['package'], package)
                        expect(page.locator('#run-summary')).to_contain_text(package)
                        self.assertEqual(state['summary']['mode'], mode)
                        self.assertIsNone(state['summary']['score'])
                        self.assertTrue(session.findings)
                        self.assertTrue(all(row['req'] in PACKAGES[package] for row in session.findings))
                        page.locator('#filter-outcome').select_option('NOT_RUN')
                        expected_count = sum(row['outcome'] == 'NOT_RUN' for row in session.findings)
                        expect(page.locator('#filter-outcome')).to_be_enabled()
                        expect(page.locator('#findings-limit')).to_contain_text(f'조건 일치 {expected_count}행')
                        self.assertTrue(all(x.inner_text() == 'NOT_RUN' for x in page.locator('#run-findings tr td:nth-child(4)').all()))
                        page.locator('#filter-reset').click()
                        expect(page.locator('#filter-reset')).to_be_enabled()
                        folder, result = verified_report(Path(output), session.folder.name)
                        self.assertEqual(result['package'], package)
                        self.assertEqual(result['mode'], mode)
                        for filename in ('index.html', 'result.json', 'report.pdf', 'manifest.json'):
                            self.assertTrue((folder / filename).is_file())
                        if mode == 'SYNTHETIC_BROWSER_FIXTURE' and package in ('DELUXE', 'PREMIUM'):
                            self.assertTrue(result['lighthouse_runs'])
                            self.assertTrue(all(run['status'] == 'MEASURED' for run in result['lighthouse_runs']), result['lighthouse_runs'])
                            self.assertTrue(all(m['status'] == 'MEASURED' for run in result['lighthouse_runs'] for m in run['evidence']['metrics']))
                        if package == 'STANDARD':
                            self.assertNotIn('lighthouse_runs', result)
                        with patch.object(host, 'open_report_folder') as opened:
                            page.locator('.nav [data-view=dashboard]').click()
                            page.locator('#open-report').click()
                            expect(page.locator('#open-report')).to_be_enabled()
                            expect(page.locator('#report-status')).to_contain_text('무결성')
                            opened.assert_called_once_with(folder)
                        page.locator('.nav [data-view=scan]').click()
                self.assertEqual(errors, [])
                self.assertEqual([r for r in requests if r.startswith(('http:', 'https:'))], [])
                # Reload with a new session instead of depending on current in-memory result.
                newest = session.folder.name
                restored = host.Session(output)
                self.assertIn(newest, [r['id'] for r in restored.command('state')['history']['records']])
                loaded = restored.command('load_history', newest)
                self.assertTrue(loaded['loaded_history'])
                self.assertTrue(loaded['report_ready'])
                # Only the new temporary fixture is changed, never a customer report.
                (restored.folder/'index.html').write_bytes(b'tampered fixture')
                with self.assertRaises(ScopeError):
                    restored.command('open_report')
                restored.close()
            finally:
                session.close()
                browser.close()

    def test_three_packages_actual_synthetic_engine(self):
        self._exercise('SYNTHETIC_ONLY', 'PARTIAL_SYNTHETIC_REPORT_SAVED')

    @unittest.skipUnless(os.environ.get('AXWI_TEST_FULL_LAB') == '1', 'explicit local full lab test')
    def test_three_packages_actual_browser_and_lab(self):
        self._exercise('SYNTHETIC_BROWSER_FIXTURE', 'PARTIAL_SYNTHETIC_BROWSER_REPORT_SAVED')

    @unittest.skipUnless(os.environ.get('AXWI_TEST_FULL_LAB') == '1', 'explicit local full lab test')
    def test_https_lab_with_coop_and_coep(self):
        from ax_web_inspector.checks.performance_status import complete_lab_runs
        from ax_web_inspector.static_scan import _SyntheticScopedTransport, inspect_synthetic_browser

        original = _SyntheticScopedTransport._request
        requests = []

        def isolated_fixture(transport, url, method='GET', **kwargs):
            requests.append((url, method))
            response = original(transport, url, method, **kwargs)
            if response.content_type.startswith('text/html'):
                return replace(response, render_headers=(*response.render_headers,
                    ('cross-origin-opener-policy', 'same-origin'),
                    ('cross-origin-embedder-policy', 'require-corp')))
            return response

        with patch.object(_SyntheticScopedTransport, '_request', isolated_fixture):
            result = inspect_synthetic_browser('DELUXE', executable_path=CHROMIUM)
        self.assertEqual(requests, [('https://fixture.test/robots.txt', 'GET'),
                                    ('https://fixture.test/', 'GET')])
        runs = result['lighthouse_runs']
        self.assertTrue(complete_lab_runs(runs, result['page_count']), runs)


class SyntheticModeTests(unittest.TestCase):
    def test_full_synthetic_dispatch_does_not_create_live_plan(self):
        package = allowed_packages()[0]
        data = dict(package=package,mode='SYNTHETIC_BROWSER_FIXTURE',url='https://ignored.invalid/',
                    pages='',resources='',approved=False,terms=False)
        self.assertEqual(host.parse_start(data), (package, 'SYNTHETIC_BROWSER_FIXTURE', None))

    def test_full_demo_cancel_before_runtime(self):
        from ax_web_inspector.gui import run_full_demo
        with tempfile.TemporaryDirectory() as output, patch('ax_web_inspector.gui.preflight') as preflight:
            self.assertEqual(run_full_demo(allowed_packages()[0], output, cancelled=lambda:True)['status'], 'CANCELLED')
            self.assertEqual(list(Path(output).iterdir()), [])
            preflight.assert_not_called()
