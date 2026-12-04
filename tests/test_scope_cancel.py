"""Safety checks: cancellation before DNS, during DNS, and on actual fixture I/O."""
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from ax_web_inspector.scope import ScanPlan, ScopeError, ScopedTransport, resolve_public, PinnedConnection


class CancelTests(unittest.TestCase):
    def test_pre_cancel_no_dns(self):
        plan=ScanPlan('https://example.com/',True,True)
        with patch('ax_web_inspector.scope.resolve_public') as resolve:
            with self.assertRaisesRegex(ScopeError,'CANCELLED'):
                ScopedTransport(plan,cancelled=lambda:True).fetch(plan.start)
            resolve.assert_not_called()

    def test_cancel_during_dns(self):
        entered, release, cancel = threading.Event(), threading.Event(), threading.Event()
        def lookup(*args,**kwargs):
            entered.set();release.wait(2)
            return [(2,1,6,'',('8.8.8.8',443))]
        def trigger():
            entered.wait(2);cancel.set()
        worker=threading.Thread(target=trigger);worker.start()
        try:
            with patch('socket.getaddrinfo',side_effect=lookup):
                start=time.monotonic()
                with self.assertRaisesRegex(ScopeError,'CANCELLED'):
                    resolve_public('example.com',443,2,cancelled=cancel.is_set)
                self.assertLess(time.monotonic()-start,1)
        finally:
            release.set();worker.join()

    def test_actual_slow_response_cancel(self):
        cancel, release, received=threading.Event(),threading.Event(),threading.Event()
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path=='/robots.txt':
                    self.send_response(404);self.send_header('Content-Length','0');self.end_headers();return
                self.send_response(200);self.send_header('Content-Length','4');self.end_headers()
                self.wfile.write(b'a');self.wfile.flush();received.set();release.wait(3)
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        original=PinnedConnection.__init__
        def fixture_init(self,host,port,address,timeout,secure):
            original(self,host,server.server_port,address,timeout,secure)
        def trigger():
            if received.wait(4):cancel.set()
        worker=threading.Thread(target=trigger);worker.start()
        try:
            p=ScanPlan('http://example.com/',True,True,request_seconds=5)
            with patch('ax_web_inspector.scope.resolve_public',return_value=('127.0.0.1',)),patch('ax_web_inspector.scope.public_ip',return_value=True),patch.object(PinnedConnection,'__init__',fixture_init):
                start=time.monotonic()
                with self.assertRaisesRegex(ScopeError,'CANCELLED'):
                    ScopedTransport(p,cancelled=cancel.is_set).fetch(p.start)
                self.assertTrue(received.is_set());self.assertLess(time.monotonic()-start,3)
        finally:
            release.set();worker.join();server.shutdown();server.server_close();thread.join()
