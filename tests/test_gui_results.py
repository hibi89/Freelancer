import os
import unittest
from ax_web_inspector.gui_results import ResultDashboard, select_rows

ROWS = [dict(req='R05', rule='resource_error', page=0, viewport='390x844', outcome='FAIL', severity='HIGH', count=2),
        dict(req='R06', rule='title', page=1, viewport='', outcome='PASS', severity='INFO', count=0),
        dict(req='R09', rule='lighthouse', page=1, viewport='', outcome='NOT_RUN', severity='INFO', count=0)]


class DashboardTests(unittest.TestCase):
    def test_combined_filters(self):
        self.assertEqual(select_rows(ROWS, outcome='NOT_RUN', page='1'), [ROWS[2]])
        self.assertEqual(select_rows(ROWS, outcome='PASS', severity='HIGH'), [])
        self.assertEqual(select_rows(ROWS, req='R05'), [ROWS[0]])
        self.assertEqual(select_rows(ROWS), ROWS)

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
    def test_real_tk_dashboard(self):
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        try:
            dashboard = ResultDashboard(root)
            dashboard.pack()
            dashboard.set_result({'findings': ROWS})
            self.assertEqual(len(dashboard.rows.get_children()), 3)
            self.assertIn('NOT_RUN 1', dashboard.summary.get())
            dashboard.outcomes.buttons['FAIL'].invoke()
            self.assertEqual(len(dashboard.rows.get_children()), 1)
            dashboard.rows.selection_set(dashboard.rows.get_children()[0]); dashboard.show_detail()
            self.assertIn('개선 방향', dashboard.detail_body.get('1.0','end'))
            dashboard.outcomes.buttons['FAIL'].invoke()
            self.assertEqual(len(dashboard.rows.get_children()), 3)
            dashboard.filters['page'].set('1')
            dashboard.filters['outcome'].set('NOT_RUN')
            dashboard.refresh()
            self.assertEqual(len(dashboard.rows.get_children()), 1)
            dashboard.rows.selection_set(dashboard.rows.get_children()[0])
            dashboard.show_detail()
            self.assertIn('통과로 계산하지 않습니다', dashboard.detail.get())
            dashboard.set_result(None)
            self.assertEqual(dashboard.rows.get_children(), ())
            self.assertEqual(dashboard.filters['page'].get(), '전체')
        finally:
            root.destroy()
