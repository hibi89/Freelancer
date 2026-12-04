"""Offline browser checks for the reference dashboard, not a scan engine test."""
import os
from pathlib import Path
import shutil
import unittest

CHROMIUM = os.environ.get('AX_CHROMIUM') or shutil.which('chromium')
HTML = Path(__file__).resolve().parent / 'index.html'


@unittest.skipUnless(CHROMIUM, 'local Chromium unavailable')
class WebPreviewTests(unittest.TestCase):
    def test_dashboard_and_safe_interactions(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=CHROMIUM, headless=True)
            try:
                page = browser.new_page(viewport={'width': 1534, 'height': 960}, offline=True, service_workers='block')
                errors, requests = [], []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.on('request', lambda r: requests.append(r.url))
                page.set_content(HTML.read_text(encoding='utf-8'), wait_until='load')
                self.assertEqual(page.locator('.kpi').count(), 4)
                self.assertEqual(page.locator('.metricring').count(), 5)
                self.assertEqual(page.locator('.kpi .value').all_text_contents(), ['—'] * 4)
                page.locator('input[value=STANDARD]').check()
                self.assertNotIn('Lighthouse', page.locator('#package-features').inner_text())
                page.locator('input[value=DELUXE]').check()
                self.assertTrue(page.locator('#top-package').inner_text().endswith('DELUXE'))
                page.locator('#quick-url').fill('https://example.com')
                page.locator('#quick-start').click()
                self.assertEqual(page.locator('#url').input_value(), 'https://example.com')
                self.assertEqual(page.locator('#scan-package').input_value(), 'DELUXE')
                page.locator('#approved').check()
                page.locator('#terms').check()
                page.locator('#url').fill('https://example.org')
                self.assertFalse(page.locator('#approved').is_checked())
                self.assertFalse(page.locator('#terms').is_checked())
                self.assertTrue(page.locator('#scan-form button[type=submit]').is_disabled())
                for view in ('history', 'reports', 'settings', 'license', 'help', 'dashboard'):
                    page.locator('.nav [data-view=' + view + ']').click()
                    self.assertTrue(page.locator('#' + view).is_visible())
                for width in (1534, 1280, 900, 650, 390):
                    page.set_viewport_size({'width': width, 'height': 960})
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width)
                self.assertEqual(errors, [])
                self.assertEqual([r for r in requests if r.startswith(('http:', 'https:'))], [])
            finally:
                browser.close()


if __name__ == '__main__':
    unittest.main()
