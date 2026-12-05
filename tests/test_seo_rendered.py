import os
import shutil
import unittest
from types import SimpleNamespace
from ax_web_inspector.scope import ScanPlan
from ax_web_inspector.checks.seo_rendered import (
    LINK_LIMIT, RENDERED_SEO_SCRIPT, analyze_rendered, sanitize_rendered_dom,
)


class RenderedSeoTests(unittest.TestCase):
    def setUp(self):
        self.plan = ScanPlan('https://fixture.test/', True, True, ('https://fixture.test/next',))

    def raw(self, links):
        return dict(title=1, description=1, h1=1, canonical=1, robots=0,
                    link_count=len(links), links=links)

    def test_scope_and_redaction(self):
        raw = self.raw(['https://fixture.test/next#part', 'https://fixture.test/next',
                        'https://fixture.test/?secret=private', 'https://other.test/',
                        'javascript:alert(1)', None])
        data = sanitize_rendered_dom(self.plan, raw)
        self.assertEqual(data['targets'], [1])
        self.assertEqual(data['unmeasured'], 4)
        self.assertNotIn('private', repr(data))
        self.assertNotIn('fixture.test', repr(data))
        obs = SimpleNamespace(outcome='OBSERVED_SCOPED', page_index=0, viewport=(390, 844),
                              status=200, dom={'rendered_seo': data})
        rows, edges = analyze_rendered([obs])
        self.assertEqual(edges, [(0, 1)])
        self.assertTrue(any(f.rule == 'rendered_links_unmeasured' and f.outcome == 'NOT_RUN' for f in rows))
        obs.status = 404
        rows, edges = analyze_rendered([obs])
        self.assertEqual(edges, [])
        self.assertTrue(all(f.outcome == 'NOT_RUN' for f in rows))

    def test_bounds_and_invalid_observation(self):
        raw = self.raw(['https://fixture.test/next'] * LINK_LIMIT)
        raw['link_count'] += 20
        self.assertEqual(sanitize_rendered_dom(self.plan, raw)['unmeasured'], 20)
        raw['title'] = True
        self.assertIsNone(sanitize_rendered_dom(self.plan, raw))
        raw['title'] = 1
        raw['links'].pop()
        self.assertIsNone(sanitize_rendered_dom(self.plan, raw))

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'), 'Chromium unavailable')
    def test_actual_dynamic_dom(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('AX_CHROMIUM') or shutil.which('chromium'), headless=True)
            try:
                context = browser.new_context(offline=True, service_workers='block')
                context.route('**/*', lambda route: route.abort())
                page = context.new_page()
                page.set_content('''<h1>Fixture</h1><script>
                    document.title='Dynamic';
                    document.head.insertAdjacentHTML('beforeend','<meta name="DESCRIPTION" content="Generated"><link rel="alternate CANONICAL" href="https://fixture.test/">');
                    document.body.insertAdjacentHTML('beforeend','<a href="https://fixture.test/next">Next</a><a href="https://other.test/">Other</a>');
                    </script>''')
                data = sanitize_rendered_dom(self.plan, page.evaluate(RENDERED_SEO_SCRIPT))
                self.assertEqual((data['title'], data['description'], data['canonical']), (1, 1, 1))
                self.assertEqual(data['targets'], [1])
                self.assertEqual(data['unmeasured'], 1)
            finally:
                browser.close()
