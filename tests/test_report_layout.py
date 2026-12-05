import os
import shutil
import tempfile
import unittest
from pathlib import Path
from ax_web_inspector.report_layout import render_layout


def sample():
    return dict(package='PREMIUM', page_count=2, edges=[(0,1)], limitations=['측정 범위 제한'], findings=[
        dict(req='R05', rule='console_error', page=0, viewport='390x844', outcome='WARN', severity='MEDIUM', count=2),
        dict(req='R09', rule='lighthouse_unavailable', page=1, viewport='', outcome='NOT_RUN', severity='INFO', count=0)])


class LayoutTests(unittest.TestCase):
    def test_counts_and_escape(self):
        r = sample()
        r['findings'][0]['rule'] = '<script>bad</script>'
        html = render_layout(r, '<unsafe>')
        self.assertIn('WARN:</span><b>1', html)
        self.assertIn('NOT_RUN:</span><b>1', html)
        self.assertIn('종합 점수: INCOMPLETE', html)
        self.assertIn('&lt;script&gt;bad&lt;/script&gt;', html)
        self.assertNotIn('<script>', html)
        self.assertIn('&lt;unsafe&gt;', html)
        self.assertIn("default-src 'none'", html)
        self.assertIn('<main>', html)
        self.assertIn('</main><footer>', html)
        self.assertIn('<th scope="col">검사 규칙</th>', html)
        self.assertIn('counter(page) " / " counter(pages)', html)

    def test_score_headline_respects_package_and_evidence(self):
        r = sample()
        r.update(mode='SCOPED_BROWSER_PARTIAL', score_readiness=dict(status='MEASURED_CANDIDATE', score=87.5))
        self.assertIn('87.50 / 100', render_layout(r, '부분 진단'))
        for package in ('STANDARD', 'DELUXE'):
            markup = render_layout(dict(r, package=package), '부분 진단')
            self.assertIn('PREMIUM 전용', markup)
            self.assertNotIn('87.50 / 100', markup)
        for variant in (dict(r, mode='SYNTHETIC_ONLY'), dict(r, score_readiness=dict(status='INCOMPLETE', score=87.5)),
                        dict(r, score_readiness=dict(status='MEASURED_CANDIDATE', score=float('nan')))):
            self.assertIn('종합 점수: INCOMPLETE', render_layout(variant, '부분 진단'))

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'), 'Chromium unavailable')
    def test_actual_offline_print(self):
        from playwright.sync_api import sync_playwright
        r = sample()
        r['findings'] *= 40
        markup = render_layout(r, '합성 검증 전용')
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as directory:
            browser = pw.chromium.launch(headless=True, executable_path=os.environ.get('AX_CHROMIUM') or shutil.which('chromium'))
            try:
                context = browser.new_context(offline=True, java_script_enabled=False, service_workers='block')
                requests = []
                def block(route):
                    requests.append(route.request.url)
                    route.abort()
                context.route('**/*', block)
                page = context.new_page()
                page.set_content(markup, wait_until='load')
                self.assertEqual(page.locator('.findings tbody tr').count(), 80)
                self.assertEqual(page.locator('.metric').count(), 5)
                for width in (1280, 390):
                    page.set_viewport_size({'width': width, 'height': 780})
                    self.assertTrue(page.locator('.metric').last.is_visible())
                    self.assertLessEqual(page.locator('table.findings').bounding_box()['width'], width)
                    self.assertEqual(page.locator('script').count(), 0)
                page.set_viewport_size({'width': 1280, 'height': 780})
                target = Path(directory) / 'report.pdf'
                page.pdf(path=str(target), format='A4', print_background=True, prefer_css_page_size=True)
                self.assertTrue(target.read_bytes().startswith(b'%PDF-'))
                self.assertFalse(requests)
            finally:
                browser.close()
