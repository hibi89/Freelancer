"""Windows/Linux smoke tests using Chromium and a test-only loopback origin."""
from contextlib import contextmanager, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import asyncio
import gc
import json
import os
import shutil
import socket
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from ax_web_inspector.report import export_report, render_html, validate_result
from ax_web_inspector.scope import PinnedConnection, ScanPlan, ScopeError
from ax_web_inspector.static_scan import inspect_browser, main


CHROMIUM = os.environ.get('AX_CHROMIUM') or shutil.which('chromium')
ORIGIN = 'http://fixture.test'


@contextmanager
def fixture(routes, *, cancel=None):
    requests = []
    release = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append((self.command, self.path, time.monotonic()))
            status, content_type, body, headers = routes.get(self.path, (404, 'text/plain', b'', {}))
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            if cancel and self.path == '/slow':
                self.wfile.write(body[:1])
                self.wfile.flush()
                cancel.set()
                release.wait(10)
            else:
                self.wfile.write(body)

        def do_POST(self):
            requests.append((self.command, self.path, time.monotonic()))
            self.send_error(405)

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    connect_init = PinnedConnection.__init__

    def to_fixture(connection, host, port, address, timeout, secure):
        connect_init(connection, host, server.server_port, address, timeout, secure)

    try:
        with (patch('ax_web_inspector.scope.resolve_public', return_value=('127.0.0.1',)),
              patch('ax_web_inspector.scope.public_ip', return_value=True),
              patch.object(PinnedConnection, '__init__', to_fixture)):
            yield requests, server.server_port
    finally:
        release.set()
        server.shutdown()
        server.server_close()
        thread.join()


def page(body, *, status=200, **headers):
    return status, 'text/html; charset=utf-8', body, headers


def paths(requests):
    return [(method, path) for method, path, _ in requests]


@unittest.skipUnless(CHROMIUM, 'Chromium executable required')
class ScopedBrowserTests(unittest.TestCase):
    def test_browser_cli_scoped_resources_and_read_only(self):
        body = b'''<!doctype html><html lang="en"><title>Inspect</title>
        <link rel="stylesheet" href="/site.css"><h1>Page</h1><img src="/missing.png">
        <script src="/denied.js"></script><img src="/outside.png">
        <script>fetch('/write.txt', {method:'POST', body:'fixture'}).catch(()=>{});
        console.error('fixture-console'); throw Error('fixture-error');</script>'''
        routes = {
            '/robots.txt': (200, 'text/plain', b'User-agent: *\nDisallow: /denied.js\n', {}),
            '/': page(body),
            '/site.css': (200, 'text/css', b'h1 { color: navy; }', {}),
        }
        with fixture(routes) as (requests, _), redirect_stdout(StringIO()) as output:
            args = ['--url', ORIGIN + '/', '--package', 'STANDARD', '--browser',
                    '--authorized', '--terms-checked', '--development-partial']
            for path in ('/site.css', '/missing.png', '/denied.js', '/write.txt'):
                args.extend(('--resource', ORIGIN + path))
            self.assertEqual(main(args), 2)
            result = json.loads(output.getvalue())
        self.assertEqual(result['coverage'], {'requested':1, 'received':1, 'cancelled':False, 'failures':[]})
        self.assertCountEqual(paths(requests), [('GET', p) for p in ('/robots.txt', '/', '/site.css', '/missing.png')])
        self.assertTrue(all(b[2] - a[2] >= .9 for a, b in zip(requests, requests[1:])))
        self.assertNotIn('lighthouse_runs', result)
        self.assertNotIn('fixture-error', repr(result))
        self.assertNotIn('/site.css', repr(result))
        for rule, expected in (('javascript_exception', 'WARN'), ('console_error', 'WARN'),
                               ('browser_resource_http_404', 'FAIL'), ('browser_requests_blocked', 'NOT_RUN')):
            rows = [row for row in result['findings'] if row['rule'] == rule]
            self.assertEqual({row['viewport'] for row in rows}, {'1280x720', '390x844'}, result)
            self.assertTrue(all(row['outcome'] == expected for row in rows), rows)

    def test_approved_redirect_and_site_csp_preserved(self):
        body = b'<title>Redirect</title><h1>OK</h1><script>throw Error("CSP blocked fixture")</script>'
        routes = {'/': page(b'', status=302, Location='/final'),
                  '/final': page(body, **{'Content-Security-Policy': "script-src 'none'"})}
        plan = ScanPlan(ORIGIN + '/', True, True, (ORIGIN + '/final',))
        with fixture(routes) as (requests, _):
            result = inspect_browser('STANDARD', plan, executable_path=CHROMIUM)
        self.assertEqual(result['coverage']['failures'], [], result)
        self.assertEqual(paths(requests), [('GET', '/robots.txt'), ('GET', '/'), ('GET', '/final')])
        self.assertEqual(result['http_evidence']['pages'][0]['final_page'], 1)
        self.assertTrue(any(row['rule'] == 'approved_redirect' for row in result['findings']))
        self.assertTrue(all(row['outcome'] == 'PASS' for row in result['findings']
                            if row['rule'] == 'javascript_exception'))

    def test_unapproved_redirect_and_budget_stop_before_next_request(self):
        for reason in ('BUDGET_LIMIT', 'ORIGIN_DENIED', 'BYTE_LIMIT'):
            with self.subTest(reason=reason):
                routes = {'/': page(b'', status=302, Location='http://other.test/forbidden')}
                if reason != 'ORIGIN_DENIED':
                    routes['/'] = page(b'<link rel="stylesheet" href="/asset.css">')
                    routes['/asset.css'] = (200, 'text/css', b'x' * 81, {})
                plan = ScanPlan(ORIGIN + '/', True, True, max_requests=2 if reason == 'BUDGET_LIMIT' else 3,
                                max_bytes=80, resources=(ORIGIN + '/asset.css',))
                with fixture(routes) as (seen, _):
                    result = inspect_browser('STANDARD', plan, executable_path=CHROMIUM)
                expected = [('GET', '/robots.txt'), ('GET', '/')]
                if reason == 'BYTE_LIMIT':
                    expected.append(('GET', '/asset.css'))
                self.assertEqual(paths(seen), expected, result)
                self.assertEqual(result['coverage']['failures'], [{'page':0, 'reason':reason}], result)

    def test_browser_native_channels_do_not_reach_loopback(self):
        routes = {'/style.css': (200, 'text/css', b'h1 {color: black}', {})}
        plan = ScanPlan(ORIGIN + '/', True, True, resources=(ORIGIN + '/style.css',))
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp, fixture(routes) as (requests, port):
            udp.bind(('127.0.0.1', 0))
            udp.settimeout(.2)
            routes['/'] = page(f'''<!doctype html><title>Egress fixture</title><h1>Test</h1>
                <script>
                  fetch('http://127.0.0.1:{port}/direct').catch(() => {{}});
                  try {{new WebSocket('ws://127.0.0.1:{port}/socket');}} catch {{}}
                  const peer = new RTCPeerConnection({{iceServers: [{{urls: 'stun:127.0.0.1:{udp.getsockname()[1]}'}}]}});
                  peer.createDataChannel('fixture');
                  peer.createOffer().then(offer => peer.setLocalDescription(offer)).catch(() => {{}});
                </script><link rel="stylesheet" href="/style.css">'''.encode())
            result = inspect_browser('STANDARD', plan, executable_path=CHROMIUM)
            with self.assertRaises(TimeoutError):
                udp.recvfrom(128)
        self.assertEqual(result['coverage']['failures'], [], result)
        self.assertEqual(paths(requests), [('GET', '/robots.txt'), ('GET', '/'), ('GET', '/style.css')])

    def test_approved_xml_sitemap_does_not_stop_following_html_or_lab(self):
        from ax_web_inspector.checks.performance_runner import unmeasured
        from unittest.mock import AsyncMock
        xml = (f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               f'<url><loc>{ORIGIN}/next</loc></url></urlset>').encode()
        plan = ScanPlan(ORIGIN+'/', True, True, (ORIGIN+'/sitemap.xml', ORIGIN+'/next'))
        routes = {'/':page(b'<title>One</title><h1>One</h1>'),
                  '/sitemap.xml':(200,'application/xml',xml,{}),
                  '/next':page(b'<title>Next</title><h1>Next</h1>')}
        async def lab(proxy, network, executable, runtime, index, response, *, progress):
            return unmeasured(index,'NOT_RUN','TEST_FIXTURE')
        with fixture(routes) as (requests, _), patch('ax_web_inspector.checks.performance_runner._runtime', return_value=object()), patch('ax_web_inspector.checks.performance_runner._audit_page', new_callable=AsyncMock) as audit:
            audit.side_effect = lab
            result = validate_result(inspect_browser('DELUXE',plan,executable_path=CHROMIUM))
        self.assertEqual(result['coverage']['received'],3)
        self.assertEqual(result['coverage']['failures'],[])
        self.assertIn(('GET','/next'),paths(requests))
        self.assertEqual([call.args[4] for call in audit.await_args_list],[0,2])
        self.assertEqual(result['lighthouse_runs'][1]['reason'],'LIGHTHOUSE_NON_HTML_DOCUMENT')
        self.assertTrue(any(row['page']==2 and row['rule']=='sitemap_lists_approved_page' and row['outcome']=='PASS' for row in result['findings']))
        self.assertTrue(any(row['page']==2 and row['viewport']=='390x844' for row in result['findings']))

    def test_proxy_verification_failure_precedes_transport(self):
        plan = ScanPlan(ORIGIN + '/', True, True)
        with (patch('ax_web_inspector.browser_scope.DenyProxy.verify', side_effect=ScopeError('BROWSER_PROXY_UNVERIFIED')),
              patch('ax_web_inspector.scope.ScopedTransport.fetch_hop') as fetch):
            result = inspect_browser('DELUXE', plan, executable_path=CHROMIUM)
        fetch.assert_not_called()
        self.assertEqual(result['coverage']['failures'], [{'page':0, 'reason':'BROWSER_PROXY_UNVERIFIED'}])
        self.assertEqual(result['lighthouse_runs'][0]['status'], 'NOT_RUN')

    def test_actual_browser_cancel_mid_response(self):
        cancelled = threading.Event()
        plan = ScanPlan(ORIGIN + '/slow', True, True)
        with fixture({'/slow': page(b'<h1>slow</h1>')}, cancel=cancelled) as (requests, _):
            result = inspect_browser('PREMIUM', plan, executable_path=CHROMIUM, cancelled=cancelled.is_set)
            self.assertLess(time.monotonic() - requests[-1][2], 5)
        self.assertEqual(paths(requests), [('GET', '/robots.txt'), ('GET', '/slow')])
        self.assertTrue(result['coverage']['cancelled'])
        self.assertEqual(result['coverage']['received'], 0)
        self.assertEqual(result['lighthouse_runs'][0]['reason'], 'CANCELLED')

    def test_missing_lighthouse_keeps_browser_findings(self):
        plan = ScanPlan(ORIGIN + '/', True, True)
        with fixture({'/': page(b'<h1>fixture</h1>')}), patch.dict(os.environ, {'AX_LIGHTHOUSE_ROOT': ''}):
            result = inspect_browser('DELUXE', plan, executable_path=CHROMIUM)
        self.assertEqual(result['coverage']['received'], 1)
        self.assertEqual(result['lighthouse_runs'][0]['reason'], 'LIGHTHOUSE_RUNTIME_MISSING')
        run = validate_result(result)['lighthouse_runs'][0]
        self.assertTrue(all(run[k] is None for k in ('blocked_requests', 'network_errors', 'http_errors')))
        self.assertIn('미관측 (0건으로 판정하지 않음)', render_html(result))
        self.assertTrue(any(row['req'] == 'R07' and row['outcome'] == 'PASS' for row in result['findings']))

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'GUI display required')
    def test_browser_gui_consent_and_report(self):
        import tkinter as tk
        from ax_web_inspector.gui import InspectorApp

        root = tk.Tk()
        root.withdraw()
        app = InspectorApp(root)
        try:
            with fixture({'/': page(b'<h1>fixture</h1>')}) as (requests, _), tempfile.TemporaryDirectory() as directory:
                app.mode.set('SCOPED_BROWSER_PARTIAL')
                app.package.set('STANDARD')
                app.url.set(ORIGIN + '/')
                app.output.set(directory)
                app.start_button.invoke()
                self.assertEqual(app.status.get(), 'APPROVAL_REQUIRED')
                self.assertFalse(requests)
                app.approved.set(True)
                app.terms_checked.set(True)
                app.start_button.invoke()
                until = time.monotonic() + 30
                while app.worker is not None and time.monotonic() < until:
                    root.update()
                    time.sleep(.03)
                self.assertIsNone(app.worker)
                self.assertEqual(app.saved_status,'PARTIAL_BROWSER_REPORT_SAVED')
                self.assertIsNotNone(app.saved_folder)
                self.assertIn('저장 완료',app.status.get())
                self.assertTrue(app.rows.get_children())
                self.assertEqual(paths(requests), [('GET', '/robots.txt'), ('GET', '/')])
        finally:
            if app.worker:
                app.cancel()
                app.worker.join(timeout=30)
            root.destroy()
            del app, root
            gc.collect()

    @unittest.skipUnless(os.environ.get('AX_LIGHTHOUSE_ROOT'), 'Pinned Lighthouse runtime required')
    def test_lighthouse_cancellation_reaps_node(self):
        from ax_web_inspector.checks.performance_runner import _NODE_RUNNER

        plan = ScanPlan(ORIGIN + '/', True, True)
        cancel = threading.Event()
        processes = []
        spawn = asyncio.create_subprocess_exec

        async def track(*args, **kwargs):
            process = await spawn(*args, **kwargs)
            if _NODE_RUNNER in args:
                processes.append(process)
                asyncio.get_running_loop().call_later(.75, cancel.set)
            return process

        with fixture({'/': page(b'<h1>fixture</h1>')}), patch('asyncio.create_subprocess_exec', track):
            result = inspect_browser('DELUXE', plan, executable_path=CHROMIUM, cancelled=cancel.is_set)
        self.assertEqual(len(processes), 1, result)
        self.assertIsNotNone(processes[0].returncode)
        self.assertTrue(result['coverage']['cancelled'])
        self.assertEqual(result['lighthouse_runs'][0]['reason'], 'CANCELLED')

    @unittest.skipUnless(os.environ.get('AX_LIGHTHOUSE_ROOT'), 'Pinned Lighthouse runtime required')
    def test_actual_lighthouse_to_html_json_and_pdf(self):
        body = b'''<!doctype html><html lang="en"><head><title>Lab</title>
        <meta name="viewport" content="width=device-width, initial-scale=1"></head>
        <body><h1>Measured sample</h1><p>Lab fixture content</p><button></button></body></html>'''
        plan = ScanPlan(ORIGIN + '/', True, True)
        with fixture({'/': page(body)}) as (requests, _):
            result = inspect_browser('PREMIUM', plan, executable_path=CHROMIUM)
        self.assertEqual(paths(requests), [('GET', '/robots.txt'), ('GET', '/')])
        self.assertEqual(result['coverage']['failures'], [], result)
        run = result['lighthouse_runs'][0]
        self.assertEqual(run['status'], 'MEASURED', run)
        self.assertEqual({row['id'] for row in run['evidence']['metrics'] if row['status'] == 'MEASURED'},
                         {'largest-contentful-paint', 'first-contentful-paint', 'total-blocking-time',
                          'speed-index', 'cumulative-layout-shift'}, run)
        self.assertTrue(any(row['req'] == 'R09' and row['outcome'] == 'PASS' for row in result['findings']))
        self.assertTrue(any(row['rule'] == 'lighthouse_button_name' and row['outcome'] == 'FAIL'
                            for row in result['findings']))
        run['evidence']['raw_url'] = ORIGIN
        self.assertNotIn(ORIGIN, repr(validate_result(result)))
        with tempfile.TemporaryDirectory() as directory:
            folder, manifest = export_report(result, directory, executable_path=CHROMIUM)
            self.assertEqual(manifest['status'], 'PARTIAL_BROWSER_REPORT_SAVED')
            self.assertFalse(manifest['sale_approved'])
            self.assertIn('largest-contentful-paint', (folder / 'index.html').read_text(encoding='utf-8'))
            self.assertTrue((folder / 'report.pdf').read_bytes().startswith(b'%PDF-'))
            evidence = json.loads((folder / 'result.json').read_text(encoding='utf-8'))
            self.assertEqual(evidence['lighthouse_runs'][0]['status'], 'MEASURED')
            self.assertNotIn(ORIGIN, repr(evidence))
