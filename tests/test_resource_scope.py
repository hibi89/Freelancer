import unittest
from unittest.mock import patch
from ax_web_inspector.scope import ScanPlan, ScopeError, ScopedTransport, Response
from ax_web_inspector.static_scan import inspect_http


class ResourceScopeTests(unittest.TestCase):
    def plan(self):
        return ScanPlan('https://example.com/',True,True,resources=('https://example.com/a.png','https://example.com/a.js'))

    def test_scope_separate(self):
        p=self.plan()
        self.assertEqual(p.authorize(p.resources[0],resource=True),p.resources[0])
        for url,resource in [(p.start,True),(p.resources[0],False),('https://else.example/a.png',True),('https://example.com/b.png',True)]:
            with self.assertRaises(ScopeError):p.authorize(url,resource=resource)
        for resources in [(p.start,),('https://else.example/a.png',),('https://example.com/a.png?x=1',)]:
            with self.assertRaises(ScopeError):ScanPlan(p.start,True,True,resources=resources)

    def test_redirect_and_robots(self):
        p=self.plan();t=ScopedTransport(p)
        with patch.object(t,'_request',side_effect=[Response(404,b'',None,''),Response(302,b'','/','')]) as request:
            with self.assertRaises(ScopeError):t.fetch_resource(p.resources[0])
            self.assertEqual(request.call_count,2)
        t=ScopedTransport(p)
        with patch.object(t,'_request',return_value=Response(200,b'User-agent: *\nDisallow: /a.png',None,'')) as request:
            with self.assertRaisesRegex(ScopeError,'ROBOTS_DENIED'):t.fetch_resource(p.resources[0])
            self.assertEqual(request.call_count,1)

    def test_partial_actual_dispatch(self):
        p=self.plan();page=Response(200,b'<img src="/a.png"><img src="/a.png"><script src="/a.js"></script><img src="/other.png"><img src="https://else.example/x">',None,'text/html')
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch',return_value=page),patch('ax_web_inspector.static_scan.ScopedTransport.fetch_resource',side_effect=[Response(200,b'not executed',None,'application/javascript'),Response(404,b'',None,'image/png')]) as resource:
            result=inspect_http('PREMIUM',p)
        self.assertEqual([c.args[0] for c in resource.call_args_list],sorted(p.resources))
        rows={f['rule']:f for f in result['findings']}
        self.assertEqual(rows['resource_http_missing']['count'],1)
        self.assertEqual(rows['resource_unapproved']['count'],2)
        self.assertEqual(rows['resource_http_ok']['count'],1)
        self.assertEqual(result['status'],'PARTIAL');self.assertIsNone(result['score'])
        self.assertNotIn('a.png',repr(result));self.assertNotIn('not executed',repr(result))
        self.assertIn('resource_http_missing',[r['rule'] for r in result['improvement_plan']['priorities']])
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch',return_value=page),patch('ax_web_inspector.static_scan.ScopedTransport.fetch_resource') as resource:
            inspect_http('DELUXE',p);resource.assert_not_called()

    def test_halt_on_resource_denial(self):
        p=self.plan();page=Response(200,b'<img src="/a.png"><script src="/a.js"></script>',None,'text/html')
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch',return_value=page),patch('ax_web_inspector.static_scan.ScopedTransport.fetch_resource',side_effect=ScopeError('ROBOTS_DENIED')) as resource:
            r=inspect_http('STANDARD',p)
        self.assertEqual(resource.call_count,1)
        self.assertTrue(any(f['rule']=='resource_request_stopped' for f in r['findings']))
        self.assertTrue(any(f['rule']=='resource_unmeasured' for f in r['findings']))

    def test_actual_http_resource_shared_budget(self):
        from http.server import HTTPServer, BaseHTTPRequestHandler
        import threading
        from ax_web_inspector.scope import PinnedConnection
        seen=[]
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.path)
                body=b'<img src="/a.png"><script src="/a.js"></script>' if self.path=='/' else b'asset'
                status=404 if self.path in ('/robots.txt','/a.png') else 200
                self.send_response(status);self.send_header('Content-Length',str(len(body)));self.send_header('Content-Type','text/html' if self.path=='/' else 'application/octet-stream');self.end_headers();self.wfile.write(body)
            def log_message(self,*args):pass
        server=HTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        original=PinnedConnection.__init__
        def fixture_init(self,host,port,address,timeout,secure):
            original(self,host,server.server_port,address,timeout,secure)
        try:
            p=ScanPlan('http://example.com/',True,True,max_requests=3,resources=('http://example.com/a.js','http://example.com/a.png'))
            with patch('ax_web_inspector.scope.resolve_public',return_value=('127.0.0.1',)),patch('ax_web_inspector.scope.public_ip',return_value=True),patch.object(PinnedConnection,'__init__',fixture_init):
                r=inspect_http('STANDARD',p)
            self.assertEqual(seen,['/robots.txt','/','/a.js'])
            self.assertTrue(any(f['rule']=='resource_request_stopped' for f in r['findings']))
            self.assertTrue(any(f['rule']=='resource_http_ok' for f in r['findings']))
        finally:
            server.shutdown();server.server_close();thread.join()
