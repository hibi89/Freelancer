import os
import unittest
from ax_web_inspector.gui_visuals import outcome_counts, metric_rows, domain_rows, OutcomeStrip, mount_metric_chart, mount_domain_chart, mount_detail


class VisualTests(unittest.TestCase):
    def test_counts_keep_unmeasured(self):
        self.assertEqual(outcome_counts([{'outcome':'PASS'}, {'outcome':'NOT_RUN'}, {'outcome':'ERROR'}]),
                         {'PASS':1,'FAIL':0,'WARN':0,'NOT_RUN':1,'ERROR':1})

    def test_metrics_missing_duplicate_wrong_unit(self):
        m = dict(id='largest-contentful-paint', value=2300, unit='ms', status='MEASURED')
        run = dict(status='MEASURED', evidence={'metrics':[m]})
        self.assertEqual(metric_rows(run)[0][1], 2300)
        self.assertIsNone(metric_rows(run)[1][1])
        for metrics in ([m,m], [dict(m,unit='s')], [dict(m,value=float('nan'))], [dict(m,value=True)]):
            self.assertIsNone(metric_rows(dict(run,evidence={'metrics':metrics}))[0][1])
        self.assertIsNone(metric_rows(dict(run,status='ERROR'))[0][1])

    def test_domains_not_score(self):
        r = {'score_readiness': {'domains': [dict(req='R04',passed=1,measured=2,expected=3)]}}
        self.assertEqual(domain_rows(r)[0], ('R04',1,2,3))
        self.assertEqual(domain_rows(r)[1], ('R05',None,None,None))
        r['score_readiness']['domains'][0]['passed']=4
        self.assertEqual(domain_rows(r)[0], ('R04',None,None,None))

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
    def test_real_widgets_and_resize(self):
        import tkinter as tk
        root = tk.Tk(); root.geometry('600x440')
        try:
            selections=[]
            strip=OutcomeStrip(root,selections.append); strip.pack(fill='x')
            strip.update_counts([{'outcome':'WARN'}],True)
            strip.buttons['WARN'].invoke(); self.assertEqual(selections,['WARN'])
            self.assertIn('1',strip.buttons['WARN']['text'])
            chart=mount_metric_chart(root,{'lighthouse_runs':[]})
            domains=mount_domain_chart(root,{})
            text=tk.StringVar(value='초기'); detail=mount_detail(root,text)
            root.update(); text.set('새 근거\n'*30); root.update()
            self.assertEqual(str(detail['state']),'disabled')
            self.assertIn('새 근거',detail.get('1.0','end'))
            self.assertGreater(len(chart.find_all()),10)
            self.assertGreater(len(domains.find_all()),10)
            root.geometry('440x360'); root.update()
            self.assertGreater(len(chart.find_all()),10)
            strip.update_counts([],False)
            self.assertEqual(str(strip.buttons['WARN']['state']),'disabled')
        finally:
            root.destroy()
