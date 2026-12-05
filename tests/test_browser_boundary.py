import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock
from ax_web_inspector.browser_scope import DenyProxy, PageRoutes, BrowserResponses
from ax_web_inspector.scope import ScanPlan, ScopedTransport, ScopeError, Response


class BoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_proxy_never_forwards_nonprobe(self):
        async with DenyProxy().listening() as proxy:
            host, port = proxy.authority.split(':')
            async def request(line):
                reader, writer = await asyncio.open_connection(host, int(port))
                try:
                    writer.write(line.encode() + b'\r\n\r\n')
                    await writer.drain()
                    return await asyncio.wait_for(reader.read(), 2)
                finally:
                    writer.close()
                    await writer.wait_closed()
            self.assertIn(b'200 OK', await request(f'GET http://{proxy.authority}/axwi-proxy-check HTTP/1.1'))
            self.assertIn(b'502 Bad Gateway', await request(f'CONNECT {proxy.authority} HTTP/1.1'))
            self.assertIn(b'502 Bad Gateway', await request('GET http://unapproved.test/ HTTP/1.1'))
            self.assertEqual(proxy.observed, {'http', 'https'})

    async def test_verify_distinguishes_admin_policy(self):
        from playwright.async_api import Error
        async with DenyProxy().listening() as proxy:
            for error, expected in [('net::ERR_BLOCKED_BY_ADMINISTRATOR', 'BROWSER_ADMIN_POLICY_BLOCKED'), ('fixture failure', 'BROWSER_PROXY_UNVERIFIED')]:
                page = SimpleNamespace(goto=AsyncMock(side_effect=Error(error)))
                with self.assertRaisesRegex(ScopeError, expected):
                    await proxy.verify(SimpleNamespace(pages=[page]), timeout=1000)

    async def test_route_approval_and_method_boundary(self):
        plan = ScanPlan('https://fixture.test/', True, True, resources=('https://fixture.test/a.js',))
        transport = ScopedTransport(plan)
        network = BrowserResponses(transport)
        network.get = AsyncMock(side_effect=lambda *a, **kw: Response(200,b'fixture',None,'application/javascript'))
        # Explicit authorization remains enforced in the actual transport/cache;
        # this route test isolates method and resource-type guards.
        routes = PageRoutes(network, SimpleNamespace(main_frame=object()), plan.start)
        def route(url, method='GET', kind='script'):
            return SimpleNamespace(request=SimpleNamespace(url=url, method=method, resource_type=kind), abort=AsyncMock(), fulfill=AsyncMock())
        denied = route(plan.resources[0], 'POST')
        await routes.route(denied)
        denied.abort.assert_awaited_once()
        network.get.assert_not_awaited()
        unsupported = route(plan.resources[0], kind='websocket')
        await routes.route(unsupported)
        unsupported.abort.assert_awaited_once()
        network.get.assert_not_awaited()
        allowed = route(plan.resources[0])
        await routes.route(allowed)
        allowed.fulfill.assert_awaited_once()
        self.assertEqual(routes.resource_evidence.snapshot()['events'][-1], (0,'GET','http',200))
        routes.active = False
        retired = route(plan.resources[0])
        await routes.route(retired)
        retired.abort.assert_awaited_once()
        self.assertEqual(network.get.await_count, 1)

    async def test_lighthouse_seed_uses_only_empty_scoped_document_with_original_policy(self):
        from ax_web_inspector.checks.performance_runner import _prepare_audit_page

        target = 'https://fixture.test/'
        resource = target + 'approved.js'
        plan = ScanPlan(target, True, True, resources=(resource,))
        network = BrowserResponses(ScopedTransport(plan))
        network.get = AsyncMock()
        body = b'<h1>Only the measured navigation can load this body</h1>'
        headers = (('cross-origin-opener-policy', 'same-origin'),
                   ('cross-origin-embedder-policy', 'require-corp'),
                   ('content-security-policy', "object-src 'none'"))
        response = Response(200, body, None, 'text/html; charset=utf-8', target, headers)
        frame = object()
        page = SimpleNamespace(main_frame=frame, route=AsyncMock(), unroute_all=AsyncMock())

        def request(url, *, resource_type='document', method='GET', request_frame=frame):
            return SimpleNamespace(
                request=SimpleNamespace(url=url, method=method, resource_type=resource_type, frame=request_frame,
                                        is_navigation_request=lambda: resource_type == 'document'),
                abort=AsyncMock(), fulfill=AsyncMock())

        foreign = request('https://other.test/')
        subframe = request(target, request_frame=object())
        non_get = request(target, method='POST')
        script = request(resource, resource_type='script')
        document = request(target)
        second = request(target)

        async def navigate(url, *, wait_until):
            self.assertEqual((url, wait_until), (target, 'load'))
            handler = page.route.await_args.args[1]
            for route in (foreign, subframe, non_get, script, document, second):
                await handler(route)
            return SimpleNamespace(status=200)

        page.goto = AsyncMock(side_effect=navigate)
        await _prepare_audit_page(page, network, target, response)

        for denied in (foreign, subframe, non_get, script, second):
            denied.abort.assert_awaited_once()
            denied.fulfill.assert_not_awaited()
        document.fulfill.assert_awaited_once()
        delivered = document.fulfill.await_args.kwargs
        self.assertNotIn(body, delivered['body'])
        self.assertEqual(delivered['headers']['cross-origin-opener-policy'], 'same-origin')
        self.assertEqual(delivered['headers']['cross-origin-embedder-policy'], 'require-corp')
        self.assertIn('sandbox allow-scripts allow-same-origin', delivered['headers']['content-security-policy'])
        self.assertIn("object-src 'none',", delivered['headers']['content-security-policy'])
        self.assertEqual(delivered['headers']['cache-control'], 'no-store')
        self.assertEqual(response.body, body)
        network.get.assert_not_awaited()
        page.unroute_all.assert_awaited_once_with(behavior='wait')
