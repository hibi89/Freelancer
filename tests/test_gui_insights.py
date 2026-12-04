import os
import unittest
from ax_web_inspector.gui_insights import insight_sections, open_insights


def fixture():
    return dict(package='PREMIUM',mode='SYNTHETIC_BROWSER_FIXTURE',
                lighthouse_runs=[dict(page=0,status='MEASURED',blocked_requests=0,network_errors=0,http_errors=0,
                    evidence=dict(version='13.7.0',chromium_version='156.0.8078.4',metrics=[
                    dict(id='largest-contentful-paint',value=2300,unit='ms',status='MEASURED'),
                    dict(id='speed-index',value=None,unit='ms',status='NOT_RUN')]))],
                score_readiness=dict(status='MEASURED_CANDIDATE',score=99,domains=[dict(req='R09',measured=1,expected=5,passed=1,weight=1)]),
                improvement_plan=dict(priorities=[dict(req='R09',severity='MEDIUM',rule='test',pages=[0],evidence_rows=1,advice='검토')]))


class InsightTests(unittest.TestCase):
    def test_package_and_synthetic_guards(self):
        r=fixture(); sections=dict(insight_sections(r))
        self.assertIn('합성 검증', sections['성능 측정'])
        self.assertIn('LCP: 2300 ms',sections['성능 측정'])
        self.assertIn('Speed Index: 미측정',sections['성능 측정'])
        self.assertIn('INCOMPLETE',sections['분야별 점수 근거'])
        self.assertNotIn('99.00',sections['분야별 점수 근거'])
        self.assertIn('검토',sections['개선 우선순위'])
        self.assertEqual(insight_sections(dict(r,package='STANDARD')),[])
        self.assertEqual(len(insight_sections(dict(r,package='DELUXE'))),1)

    def test_missing_and_scoped_candidate(self):
        r=fixture(); r.update(mode='SCOPED_BROWSER_PARTIAL',lighthouse_runs=[dict(page=0,status='ERROR',reason='TIMEOUT',evidence=None)])
        sections=dict(insight_sections(r))
        self.assertIn('TIMEOUT',sections['성능 측정'])
        self.assertIn('99.00/100',sections['분야별 점수 근거'])
        self.assertIn('미측정',dict(insight_sections(dict(r,lighthouse_runs=[])))['성능 측정'])

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','display unavailable')
    def test_actual_tk_window(self):
        import tkinter as tk
        from tkinter import ttk
        root=tk.Tk(); root.withdraw()
        try:
            window=open_insights(root,fixture())
            root.update_idletasks(); root.update()
            tabs=next(x for x in window.winfo_children() if isinstance(x,ttk.Notebook))
            self.assertEqual(len(tabs.tabs()),3)
            for tab in tabs.tabs():
                tabs.select(tab); root.update_idletasks()
                body=next(x for x in window.nametowidget(tab).winfo_children() if isinstance(x,tk.Text))
                self.assertEqual(str(body['state']),'disabled')
                self.assertTrue(body.get('1.0','end').strip())
            window.destroy()
            self.assertIsNone(open_insights(root,dict(package='STANDARD')))
        finally:
            root.destroy()

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','display unavailable')
    def test_dashboard_button_and_stale_window(self):
        import tkinter as tk
        from ax_web_inspector.gui_results import ResultDashboard
        root=tk.Tk(); root.withdraw()
        try:
            dashboard=ResultDashboard(root); dashboard.pack()
            self.assertEqual(str(dashboard.insights_button['state']), 'disabled')
            dashboard.set_result(fixture())
            self.assertEqual(str(dashboard.insights_button['state']), 'normal')
            dashboard.insights_button.invoke(); root.update_idletasks()
            first=dashboard.insight_window
            self.assertTrue(first.winfo_exists())
            dashboard.insights_button.invoke()
            self.assertIs(dashboard.insight_window,first)
            dashboard.set_result(None)
            self.assertFalse(first.winfo_exists())
            self.assertEqual(str(dashboard.insights_button['state']), 'disabled')
            dashboard.set_result(dict(package='STANDARD'))
            self.assertEqual(str(dashboard.insights_button['state']), 'disabled')
        finally:
            root.destroy()
