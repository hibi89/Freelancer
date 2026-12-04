import unittest
from ax_web_inspector.gui_web_summary import dashboard_summary, METRICS


class SummaryTests(unittest.TestCase):
    def base(self, package='PREMIUM', mode='SCOPED_BROWSER_PARTIAL'):
        return dict(package=package, mode=mode, page_count=2, findings=[{'outcome': 'FAIL'}])

    def test_missing_and_synthetic_never_score(self):
        result = self.base(mode='SYNTHETIC_ONLY')
        result['score_readiness'] = {'status': 'MEASURED_CANDIDATE', 'score': 100}
        summary = dashboard_summary(result)
        self.assertIsNone(summary['score'])
        self.assertEqual(summary['score_status'],'INCOMPLETE')
        self.assertTrue(all(m['value'] is None for m in summary['metrics']))
        self.assertEqual(summary['counts'], {'FAIL': 1})

    def test_measured_zero_and_page_selection(self):
        result = self.base()
        result['score_readiness'] = {'status': 'MEASURED_CANDIDATE', 'score': 0, 'domains': [{'req':'R04','score':0,'measured':2,'expected':2}]}
        metrics = [dict(id=key, value=0 if i==2 else None, status='MEASURED' if i==2 else 'NOT_RUN') for i,key in enumerate(METRICS)]
        evidence = dict(version='13.7.0', metrics=metrics, accessibility=[{'status':'FAIL'}])
        result['lighthouse_runs'] = [dict(page=0,status='MEASURED',evidence=evidence),dict(page=1,status='NOT_RUN',evidence=None)]
        summary = dashboard_summary(result)
        self.assertEqual(summary['score'],0)
        self.assertEqual(summary['metrics'][2]['value'],0)
        self.assertEqual((summary['lab_measured'],summary['lab_expected']),(1,10))
        self.assertEqual(summary['audit_counts'],{'FAIL':1})
        self.assertEqual(summary['domains'][0]['score'],0)
        result['lighthouse_runs'].reverse()
        self.assertEqual(dashboard_summary(result)['metrics'][2]['value'],0)

    def test_standard_no_premium_or_lab(self):
        result = self.base('STANDARD')
        result.update(score_readiness={'status':'MEASURED_CANDIDATE','score':100}, improvement_plan={'priorities':[{}]}, lighthouse_runs=[{}])
        summary = dashboard_summary(result)
        self.assertEqual(summary['score_status'],'NOT_APPLICABLE')
        self.assertIsNone(summary['score'])
        self.assertEqual(summary['priorities'],[])
        self.assertEqual(summary['lab_expected'],0)
