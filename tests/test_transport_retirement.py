import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from ax_web_inspector.scope import ScanPlan, ScopeError, ScopedTransport, PinnedConnection


class TransportRetirementTests(unittest.TestCase):
    def setUp(self):
        self.arrivals = []
        self.entered = threading.Event()
        self.release = threading.Event()
        self.cancelled = threading.Event()
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                owner.arrivals.append((self.path, time.monotonic()))
                if self.path == '/robots.txt':
                    body = b'User-agent: *\nDisallow: /denied'
                elif self.path == '/slow':
                    owner.entered.set()
                    owner.release.wait(5)
                    body = b'late'
                elif self.path == '/large':
                    body = b'x' * 128
                else:
                    body = b'OK'
                try:
                    self.send_response(200)
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        original = PinnedConnection.__init__
        port = self.server.server_port

        def fixture_init(obj, host, ignored_port, address, timeout, secure):
            original(obj, host, port, address, timeout, secure)

        self.patches = [patch('ax_web_inspector.scope.resolve_public', return_value=('127.0.0.1',)),
                        patch('ax_web_inspector.scope.public_ip', return_value=True),
                        patch.object(PinnedConnection, '__init__', fixture_init)]
        for p in self.patches:
            p.start()
        self.addCleanup(self.cleanup)

    def cleanup(self):
        self.release.set()
        for p in reversed(self.patches):
            p.stop()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)

    def transport(self, **limits):
        plan = ScanPlan('http://example.test/', True, True,
                        tuple('http://example.test/' + name for name in ('slow', 'large', 'denied')), **limits)
        return ScopedTransport(plan, cancelled=self.cancelled.is_set)

    def test_rate_from_retirement_after_slow_dns(self):
        def resolve(*args, **kwargs):
            if not self.arrivals:
                time.sleep(1.05)
            return ('127.0.0.1',)
        with patch('ax_web_inspector.scope.resolve_public', side_effect=resolve):
            self.assertEqual(self.transport().fetch('http://example.test/').body, b'OK')
        self.assertEqual([p for p, _ in self.arrivals], ['/robots.txt', '/'])
        self.assertGreaterEqual(self.arrivals[1][1] - self.arrivals[0][1], .95)

    def test_robots_denial_no_target_request(self):
        with self.assertRaisesRegex(ScopeError, 'ROBOTS_DENIED'):
            self.transport().fetch('http://example.test/denied')
        self.assertEqual([p for p, _ in self.arrivals], ['/robots.txt'])

    def test_byte_limit(self):
        with self.assertRaisesRegex(ScopeError, 'BYTE_LIMIT'):
            self.transport(max_bytes=64).fetch('http://example.test/large')
        self.assertEqual([p for p, _ in self.arrivals], ['/robots.txt', '/large'])

    def test_cancel_during_response(self):
        transport = self.transport()
        errors = []
        def run():
            try:
                transport.fetch('http://example.test/slow')
            except ScopeError as exc:
                errors.append(str(exc))
        worker = threading.Thread(target=run, daemon=True)
        worker.start()
        try:
            self.assertTrue(self.entered.wait(4))
            self.cancelled.set()
            worker.join(2)
            self.assertFalse(worker.is_alive())
            self.assertEqual(errors, ['CANCELLED'])
        finally:
            self.release.set()
            worker.join(2)
