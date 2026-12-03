import os
import shutil
import unittest
from ax_web_inspector.browser import FixtureResource, Observation
from ax_web_inspector.scope import ScanPlan, Response, ScopeError
from ax_web_inspector.checks.seo import analyze_documents
from ax_web_inspector.orchestrator import summarize, inspect_fixture


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.plan = ScanPlan('https://fixture.test/', True, True, ('https://fixture.test/missing',))
        self.responses = {self.plan.start:Response(200,b'<title>Test</title><a href="/missing">a</a><a href="/?secret=xxx">b</a><a href="https://other.test/">c</a>',None,'text/html'),self.plan.pages[1]:Response(404,b'',None,'text/html')}
        self.obs = [Observation(0,(390,844),None,1,0,1,1,(),{'broken_images':1,'missing_alt':1,'horizontal_overflow_px':20},'OBSERVED_FIXTURE')]

    def test_graph(self):
        findings, edges = analyze_documents(self.plan,self.responses)
        self.assertEqual(edges,[(0,1)])
        self.assertTrue(any(f.rule=='links_outside_approved_scope' and f.count==2 for f in findings))
        self.assertNotIn('secret',repr(findings))

    def test_package_dispatch(self):
        a = summarize('STANDARD',self.plan,self.responses,self.obs)
        b = summarize('DELUXE',self.plan,self.responses,self.obs)
        p = summarize('PREMIUM',self.plan,self.responses,self.obs)
        self.assertEqual({f['req'] for f in a['findings']},{'R04','R05'})
        self.assertEqual({f['req'] for f in b['findings']},{'R06','R07','R08','R09','R10'})
        self.assertEqual(p['score'],None)
        self.assertEqual(p['status'],'PARTIAL')
        self.assertTrue(any(f['rule']=='link_http_missing' and f['outcome']=='FAIL' for f in a['findings']))
        self.assertTrue(any(f['rule']=='horizontal_overflow' and f['count']==20 for f in b['findings']))
        with self.assertRaises(ScopeError): summarize('INVALID',self.plan,self.responses,self.obs)

    def test_base_and_duplicate(self):
        response = Response(200,b'<base href="https://else.test/"><title>x</title><a href="/missing">a</a>',None,'text/html')
        rows, edges = analyze_documents(self.plan,{u:response for u in self.plan.pages})
        self.assertEqual(edges,[])
        self.assertEqual(sum(f.rule=='duplicate_title' for f in rows),2)

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'),'Chromium missing')
    def test_actual_fixture_pipeline(self):
        plan=ScanPlan('https://fixture.test/',True,True)
        resources={plan.start:FixtureResource(b'<html><body><h1>x</h1><div style="width:700px">wide</div><script>throw new Error("fixture")</script></body></html>')}
        result=inspect_fixture('PREMIUM',plan,resources,executable_path=os.environ.get('AX_CHROMIUM') or shutil.which('chromium'))
        self.assertTrue(any(f['rule']=='javascript_exception' and f['count']==1 for f in result['findings']))
        self.assertTrue(any(f['rule']=='horizontal_overflow' and f['count']>0 for f in result['findings']))
        self.assertTrue(any(f['rule']=='missing_title' and f['outcome']=='WARN' for f in result['findings']))
        self.assertIsNone(result['score'])
