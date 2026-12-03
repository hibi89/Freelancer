import unittest
from unittest.mock import patch, MagicMock
import socket
from ax_web_inspector.scope import (ScanPlan, ScopeError, ScopedTransport, Response, normalize_url, public_ip, resolve_public, PinnedConnection)

class ScopeTests(unittest.TestCase):
    def plan(self, **kw):
        return ScanPlan('https://example.com/', True, True, ('https://example.com/about',), **kw)
    def test_consent_limits(self):
        for args in [(False,True),(True,False),(1,True)]:
            with self.assertRaises(ScopeError): ScanPlan('https://example.com/', *args)
        with self.assertRaises(ScopeError): self.plan(max_pages=1)
    def test_invalid_urls(self):
        for url in ['file:///etc/passwd','http://127.0.0.1/','http://[::1]/','http://169.254.169.254/','http://2130706433/','http://0x7f000001/','https://user:pw@example.com/','https://example.com:444/','https://example.com/%2e%2e/a','https://example.com/logout','https://example.com/?token=x','https://example.com/a\\b','https://example.com/%252f']:
            with self.subTest(url=url),self.assertRaises(ScopeError): normalize_url(url)
    def test_scope(self):
        p=self.plan()
        self.assertEqual(p.authorize('https://EXAMPLE.com:443/about#part'),'https://example.com/about')
        for url,method in [('https://example.com/other','GET'),('https://example.com/about','POST'),('https://other.com/','GET'),('http://example.com/','GET')]:
            with self.assertRaises(ScopeError): p.authorize(url,method)
    def test_ip(self):
        for ip in ['127.0.0.1','10.0.0.1','169.254.169.254','100.64.0.1','::1','::ffff:8.8.8.8','224.0.0.1','2001:db8::1','192.0.2.1']:
            self.assertFalse(public_ip(ip),ip)
        self.assertTrue(public_ip('8.8.8.8'))
    def test_mixed_dns(self):
        with patch('socket.getaddrinfo',return_value=[(2,1,6,'',('8.8.8.8',443)),(2,1,6,'',('127.0.0.1',443))]):
            with self.assertRaises(ScopeError): resolve_public('example.com',443)
    def test_pinned_peer(self):
        sock=MagicMock();sock.getpeername.return_value=('8.8.8.8',80)
        with patch('socket.socket',return_value=sock),patch('socket.getaddrinfo',side_effect=AssertionError('unexpected DNS')):
            c=PinnedConnection('example.com',80,'8.8.8.8',1,False);c.connect();sock.connect.assert_called_once_with(('8.8.8.8',80));c.close()
        sock.getpeername.return_value=('127.0.0.1',80)
        with patch('socket.socket',return_value=sock):
            with self.assertRaises(ScopeError): PinnedConnection('example.com',80,'8.8.8.8',1,False).connect()
    def test_robots_redirect(self):
        t=ScopedTransport(self.plan())
        with patch.object(t,'_request',side_effect=[Response(200,b'User-agent: *\nDisallow: /about',None,''),Response(302,b'','/about','')]) as req:
            with self.assertRaisesRegex(ScopeError,'ROBOTS_DENIED'): t.fetch(t.plan.start)
            self.assertEqual(req.call_count,2)
        t=ScopedTransport(self.plan())
        with patch.object(t,'_request',side_effect=[Response(404,b'',None,''),Response(302,b'','http://127.0.0.1/','')]) as req:
            with self.assertRaises(ScopeError): t.fetch(t.plan.start)
            self.assertEqual(req.call_count,2)
    def test_approved_redirect(self):
        t=ScopedTransport(self.plan())
        with patch.object(t,'_request',side_effect=[Response(404,b'',None,''),Response(302,b'','/about',''),Response(200,b'ok',None,'text/html')]):
            self.assertEqual(t.fetch(t.plan.start).body,b'ok')
    def test_budget(self):
        t=ScopedTransport(self.plan(max_requests=1))
        t.budget.reserve()
        with self.assertRaises(ScopeError): t.budget.reserve()
    def test_robots_failure(self):
        t=ScopedTransport(self.plan())
        with patch.object(t,'_request',return_value=Response(503,b'',None,'')):
            with self.assertRaisesRegex(ScopeError,'ROBOTS_UNCONFIRMED'): t.fetch(t.plan.start)

if __name__=='__main__': unittest.main()

class LocalTransportTests(unittest.TestCase):
    def test_actual_http_with_test_only_loopback_override(self):
        from http.server import HTTPServer, BaseHTTPRequestHandler
        import threading
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = b'User-agent: *\nDisallow:' if self.path == '/robots.txt' else b'<html>fixture</html>'
                self.send_response(200); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
            def log_message(self,*args): pass
        server=HTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        original=PinnedConnection.__init__
        def fixture_init(self,host,port,address,timeout,secure):
            original(self,host,server.server_port,address,timeout,secure)
        try:
            p=ScanPlan('http://example.com/',True,True)
            with patch('ax_web_inspector.scope.resolve_public',return_value=('127.0.0.1',)),patch('ax_web_inspector.scope.public_ip',return_value=True),patch.object(PinnedConnection,'__init__',fixture_init):
                r=ScopedTransport(p).fetch(p.start)
                self.assertEqual((r.status,r.body),(200,b'<html>fixture</html>'))
            with self.assertRaises(ScopeError): ScanPlan('http://127.0.0.1/',True,True)
        finally:
            server.shutdown();server.server_close();thread.join()
