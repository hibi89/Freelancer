"""Exercise the actual connected HTML through the production IPC with a controlled worker."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from ax_web_inspector import gui_web_host as host

CHROMIUM = os.environ.get('AX_CHROMIUM') or shutil.which('chromium')
HTML = Path(host.__file__).parent / 'gui_web' / 'index.html'


@unittest.skipUnless(CHROMIUM, 'local Chromium unavailable; set AX_CHROMIUM')
class ConnectedWebTests(unittest.TestCase):
    def test_connected_filter_and_output_selection(self):
        from playwright.sync_api import sync_playwright, expect
        rows = [dict(req='R04', rule='http_status', page=0, outcome='PASS' if i < 50 else 'FAIL',
                     severity='HIGH', count=1, viewport='') for i in range(250)]

        def worker(events, cancelled, package, output, plan, mode, progress):
            from ax_web_inspector.report_trace import check_trace
            result=dict(package=package, mode=mode, page_count=1, findings=rows)
            result['check_trace']=check_trace(result)
            events.put({'status': 'PARTIAL_SYNTHETIC_REPORT_SAVED', 'folder': None,
                        'result': result})

        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, sync_playwright() as pw:
            session = host.Session(a)
            browser = pw.chromium.launch(executable_path=CHROMIUM, headless=True)
            try:
                context = browser.new_context(offline=True, service_workers='block', accept_downloads=False)
                context.route('**/*', lambda route: route.abort())
                page = context.new_page()
                errors, requests = [], []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.on('request', lambda r: requests.append(r.url))
                host.attach(page, session)
                with patch.object(host, '_run_worker', worker), patch.object(host, 'allowed_packages', return_value=('STANDARD',)):
                    page.set_content(HTML.read_text(encoding='utf-8'), wait_until='load')
                    expect(page.locator('#host-status')).to_contain_text('로컬 엔진 연결')
                    page.locator('.nav [data-view=scan]').click()
                    expect(page.locator('#scan-package')).to_have_value('STANDARD')
                    expect(page.locator('#scan-form button[type=submit]')).to_be_enabled()
                    expect(page.locator('#live-fields')).to_be_hidden()
                    page.locator('#mode').select_option('SCOPED_HTTP_PARTIAL')
                    expect(page.locator('#live-fields')).to_be_visible()
                    page.locator('#url').fill('https://example.com')
                    page.locator('#preview-scope').click()
                    expect(page.locator('#scope-preview')).to_contain_text('https://example.com/')
                    expect(page.locator('#approved')).to_be_enabled()
                    page.locator('#pages').fill('https://example.com/next')
                    expect(page.locator('#approved')).to_be_disabled()
                    expect(page.locator('#scan-form button[type=submit]')).to_be_disabled()
                    page.locator('#mode').select_option('SYNTHETIC_ONLY')
                    page.locator('#scan-form button[type=submit]').click()
                    expect(page.locator('#run-findings tr')).to_have_count(100)
                    expect(page.locator('#filter-next')).to_be_enabled()
                    page.locator('#filter-outcome').select_option('FAIL')
                    expect(page.locator('#findings-limit')).to_contain_text('조건 일치 200행')
                    page.locator('#filter-next').click()
                    expect(page.locator('#findings-limit')).to_contain_text('101–200행')
                    first=page.locator('#run-findings [data-finding-detail]').first
                    check_id=first.get_attribute('data-finding-detail')
                    first.click()
                    expect(page.locator('#detail-body')).to_contain_text(check_id)
                    expect(page.locator('#detail-body')).to_contain_text('미기록')
                    page.locator('#detail-close').click()
                    expect(first).to_be_focused()
                    expect(page.locator('#filter-next')).to_be_disabled()
                    page.locator('#filter-prev').click()
                    expect(page.locator('#findings-limit')).to_contain_text('1–100행')
                    page.locator('.nav [data-view=settings]').click()
                    expect(page.locator('#output-path')).to_have_text(str(Path(a).resolve()))
                    with patch.object(host, 'choose_output', return_value=Path(b).resolve()):
                        page.locator('#choose-output').click()
                        expect(page.locator('#output-path')).to_have_text(str(Path(b).resolve()))
                    page.locator('.nav [data-view=scan]').click()
                    expect(page.locator('#filter-next')).to_be_disabled()
                    expect(page.locator('#run-findings tr')).to_have_count(0)
                    for width in (1534, 1280, 900, 650, 390):
                        page.set_viewport_size({'width': width, 'height': 960})
                        self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width)
                    self.assertEqual(errors, [])
                    self.assertEqual([r for r in requests if r.startswith(('http:', 'https:'))], [])
            finally:
                session.close()
                browser.close()


if __name__ == '__main__':
    unittest.main()
