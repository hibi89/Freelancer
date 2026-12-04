import os
import unittest
from ax_web_inspector.gui_results import ResultDashboard, result_summary, select_rows

ROWS = [dict(req='R05', rule='resource_error', page=0, viewport='390x844', outcome='FAIL', severity='HIGH', count=2),
        dict(req='R06', rule='title', page=1, viewport='', outcome='PASS', severity='INFO', count=0),
        dict(req='R09', rule='lighthouse', page=1, viewport='', outcome='NOT_RUN', severity='INFO', count=0)]


class TraceDashboardTests(unittest.TestCase):
    def test_filters(self):
        self.assertEqual(select_rows(ROWS, viewport='390x844'), ROWS[:1])
        self.assertEqual(select_rows(ROWS, viewport='390x844', outcome='PASS'), [])

    def test_score_summary_gate(self):
        result = dict(package='PREMIUM', mode='SCOPED_BROWSER_PARTIAL', score_readiness=dict(score=85.5, status='MEASURED_CANDIDATE'))
        self.assertIn('85.50/100', result_summary(result))
        self.assertIn('INCOMPLETE', result_summary(dict(result, mode='SYNTHETIC_BROWSER_FIXTURE')))
        self.assertNotIn('85.50', result_summary(dict(result, package='STANDARD')))
        self.assertIn('INCOMPLETE', result_summary(dict(result, score_readiness=dict(score=101, status='MEASURED_CANDIDATE'))))
        self.assertEqual(result_summary(None), '진단 결과 없음')

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
    def test_real_tk_trace_after_filter_and_reset(self):
        import tkinter as tk
        root = tk.Tk(); root.withdraw()
        try:
            d = ResultDashboard(root)
            d.pack()
            traces = [dict(check_id=f'C{i}', observed_at=None, evidence_ids=[]) for i in range(3)]
            traces[2].update(observed_at='2026-12-04T03:00:00+00:00', evidence_ids=['lighthouse.page.1'])
            d.set_result(dict(findings=ROWS, check_trace=traces))
            d.filters['outcome'].set('NOT_RUN'); d.refresh()
            self.assertEqual(d.rows.get_children(), ('2',))
            d.rows.selection_set('2'); d.show_detail()
            self.assertIn('검사 ID C2', d.detail.get())
            self.assertIn('lighthouse.page.1', d.detail.get())
            self.assertIn('통과로 계산하지 않습니다', d.detail.get())
            d.reset_filters()
            self.assertEqual(len(d.rows.get_children()), 3)
            d.set_result(None)
            self.assertEqual(d.rows.get_children(), ())
            self.assertNotIn('C2', d.detail.get())
        finally:
            root.destroy()
