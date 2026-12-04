import copy
import hashlib
import unittest
from ax_web_inspector.scope import ScanPlan, ScopeError
from ax_web_inspector.report_context import capture_context, clean_context, context_html


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.plan = ScanPlan('https://fixture.test/private', True, True, resources=('https://fixture.test/private.png',), max_requests=12)
        self.mode = 'SCOPED_HTTP_PARTIAL'

    def test_capture_and_render(self):
        ctx = clean_context(capture_context(self.plan,self.mode),1,self.mode)
        self.assertEqual(ctx['limits']['max_requests'],12)
        self.assertEqual(ctx['resources'][0]['url_sha256'],hashlib.sha256(self.plan.resources[0].encode()).hexdigest())
        self.assertIsNone(ctx['playwright'])
        markup=context_html(ctx)
        self.assertIn('재현 조건',markup)
        self.assertIn('최대 요청: 12',markup)
        for secret in ('fixture.test','private'):
            self.assertNotIn(secret,repr(ctx));self.assertNotIn(secret,markup)

    def test_reject_forged_context(self):
        for field, value in [('python','<script>'),('playwright','1.2.3'),('limits',{'max_pages':True}),('resources',[{'id':0,'url_sha256':'raw-secret'}])]:
            ctx=capture_context(self.plan,self.mode);ctx[field]=value
            with self.subTest(field=field),self.assertRaises(ScopeError):clean_context(ctx,1,self.mode)
        ctx=capture_context(self.plan,self.mode)
        with self.assertRaises(ScopeError):clean_context(ctx,1,'SYNTHETIC_ONLY')
