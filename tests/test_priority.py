import unittest
from ax_web_inspector.orchestrator import summarize
from ax_web_inspector.orchestrator_priority import improvement_plan
from ax_web_inspector.report import render_html, validate_result
from ax_web_inspector.scope import ScanPlan, Response
from ax_web_inspector.browser import Observation


class PriorityTests(unittest.TestCase):
    def result(self,package='PREMIUM'):
        plan=ScanPlan('https://fixture.test/',True,True,('https://fixture.test/missing',))
        responses={plan.start:Response(200,b'<h1>fixture</h1><a href="/missing">bad</a>',None,'text/html'),plan.pages[1]:Response(404,b'',None,'text/html')}
        observations=[Observation(0,vp,None,1,0,0,0,(),{'horizontal_overflow_px':50,'missing_alt':1,'broken_images':0},'OBSERVED_FIXTURE') for vp in ((1280,720),(390,844))]
        return summarize(package,plan,responses,observations)

    def test_grouping_and_severity(self):
        r=self.result();p=r['improvement_plan'];rows=p['priorities']
        self.assertIsNone(r['score']);self.assertEqual(p['score_status'],'INCOMPLETE')
        self.assertGreater(p['unmeasured_rows'],0)
        self.assertEqual(rows[0]['severity'],'HIGH')
        self.assertTrue(rows[0]['confirmed_failure'])
        overflow=[x for x in rows if x['rule']=='horizontal_overflow']
        self.assertEqual(len(overflow),1);self.assertEqual(overflow[0]['pages'],[0]);self.assertEqual(overflow[0]['evidence_rows'],2)
        self.assertEqual(len(overflow[0]['viewports']),2)
        self.assertIn('개선 우선순위',render_html(r))

    def test_report_recomputes_priorities(self):
        r=self.result();r['improvement_plan']={'priorities':[{'advice':'<script>bad</script>'}],'score_status':'COMPLETE'}
        cleaned=validate_result(r)
        self.assertEqual(cleaned['improvement_plan'],improvement_plan(cleaned['findings']))
        self.assertNotIn('<script>',render_html(r))

    def test_non_premium_omits_priority(self):
        for package in ('STANDARD','DELUXE'):
            r=self.result(package)
            self.assertNotIn('improvement_plan',r)
            r['improvement_plan']={'priorities':[]}
            self.assertNotIn('improvement_plan',validate_result(r))
            self.assertNotIn('개선 우선순위',render_html(r))
