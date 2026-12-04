import os
import shutil
import unittest
from types import SimpleNamespace
from ax_web_inspector.checks.ui_extra import UI_EXTRA_SCRIPT, extra_ui_findings


class ExtraUITests(unittest.TestCase):
    def rows(self, data):
        obs = SimpleNamespace(page_index=0, viewport=(390,844), outcome='OBSERVED_FIXTURE', dom={'ui_extra':data})
        return {f.rule:f for f in extra_ui_findings(obs)}

    def test_missing_or_inconsistent(self):
        self.assertTrue(all(f.outcome == 'NOT_RUN' for f in self.rows(None).values()))
        self.assertTrue(all(f.outcome == 'NOT_RUN' for f in self.rows(dict(control_sample=1,control_omitted=0,overlapping_controls=3,clipped_controls=0,contrast_measured=0,low_contrast=0,contrast_unknown=0)).values()))

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'), 'Chromium missing')
    def test_real_offline_dom(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,executable_path=os.environ.get('AX_CHROMIUM') or shutil.which('chromium'))
            try:
                context=browser.new_context(offline=True, service_workers='block', viewport={'width':390,'height':844})
                context.route('**/*',lambda route:route.abort())
                page=context.new_page()
                page.set_content('''<body style="background:white;color:black"><p style="color:#ddd">Low</p><p style="color:black">Good</p><p style="background-image:linear-gradient(red,blue)">Unknown</p><button style="position:absolute;top:160px;left:20px;width:90px;height:30px">A</button><button style="position:absolute;top:165px;left:35px;width:90px;height:30px">B</button><button style="display:block;width:35px;white-space:nowrap;overflow:hidden">Long content</button></body>''')
                data=page.evaluate(UI_EXTRA_SCRIPT)
                rows=self.rows(data)
                self.assertGreaterEqual(data['contrast_measured'],2)
                self.assertGreaterEqual(data['low_contrast'],1)
                self.assertGreaterEqual(data['contrast_unknown'],1)
                self.assertEqual(rows['overlapping_control_candidates'].outcome,'WARN')
                self.assertEqual(rows['clipped_control_candidates'].outcome,'WARN')
                self.assertEqual(rows['solid_background_contrast_candidates'].outcome,'WARN')
                self.assertEqual(rows['contrast_sample_coverage'].outcome,'NOT_RUN')
                page.set_content('<body style="background:white;color:black"><p>Good text</p><button style="background:white;color:black">Normal</button></body>')
                rows=self.rows(page.evaluate(UI_EXTRA_SCRIPT))
                self.assertEqual(rows['overlapping_control_candidates'].outcome,'PASS')
                self.assertEqual(rows['solid_background_contrast_candidates'].outcome,'PASS')
            finally:
                browser.close()
