import unittest
from unittest.mock import patch
from ax_web_inspector.scope import ScanPlan, Response, ScopeError, ConservativeRobots
from ax_web_inspector.static_scan import inspect_http


class StaticTests(unittest.TestCase):
    def test_robots_denial_groups_and_encoded_path(self):
        r=ConservativeRobots(b'User-agent: *\nDisallow: /private\nAllow: /private/public\nUser-agent: AXWebInspector\nDisallow: /admin\n')
        for path in ('/private/public','/%70rivate','/admin'):
            self.assertFalse(r.can_fetch('AXWebInspector','https://example.com'+path))
        self.assertTrue(r.can_fetch('AXWebInspector','https://example.com/ok'))
        for raw in (b'User-agent: *\nDisallow: /*.pdf$',b'User-agent: *\nCrawl-delay: 5',b'Disallow: /private',b'User-agent: *\nDisallow: /%70rivate'):
            with self.assertRaises(ScopeError): ConservativeRobots(raw)

    def test_scoped_partial(self):
        plan=ScanPlan('https://example.com/',True,True,('https://example.com/missing',))
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch',side_effect=[Response(200,b'<title>Site</title><a href="/missing">link</a>',None,'text/html'),Response(404,b'',None,'text/html')]) as fetch:
            result=inspect_http('PREMIUM',plan)
        self.assertEqual(fetch.call_count,2)
        self.assertEqual(result['mode'],'SCOPED_HTTP_PARTIAL')
        self.assertEqual(result['coverage']['received'],2)
        self.assertTrue(any(f['rule']=='link_http_missing' and f['outcome']=='FAIL' for f in result['findings']))
        self.assertTrue(any(f['req']=='R09' and f['outcome']=='NOT_RUN' for f in result['findings']))
        self.assertIsNone(result['score'])
        self.assertNotIn('example.com',repr(result))

    def test_stop_on_denial_and_cancel(self):
        p=ScanPlan('https://example.com/',True,True,('https://example.com/next',))
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch',side_effect=ScopeError('ROBOTS_DENIED')) as fetch:
            r=inspect_http('STANDARD',p)
        self.assertEqual(fetch.call_count,1)
        self.assertEqual(r['coverage']['failures'],[{'page':0,'reason':'ROBOTS_DENIED'}])
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch') as fetch:
            r=inspect_http('STANDARD',p,cancelled=lambda:True)
            fetch.assert_not_called()
        self.assertTrue(r['coverage']['cancelled'])
