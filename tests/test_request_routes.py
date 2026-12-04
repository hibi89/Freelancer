import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from ax_web_inspector.browser_scope import PageRoutes
from ax_web_inspector.scope import ScopeError
from ax_web_inspector.checks.behavior_request import request_findings


class RouteEvidenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_route_outcomes_preserve_policy_and_mask_urls(self):
        url = 'https://fixture.test/private.png'
        network = SimpleNamespace(plan=SimpleNamespace(resources=(url,)),
                                  transport=SimpleNamespace(cancelled=lambda: False, budget=SimpleNamespace(remaining=Mock(return_value=1))),
                                  get=AsyncMock(), failure=None)
        routes = PageRoutes(network, None, 'https://fixture.test/')
        def request(target=url, method='GET'):
            return SimpleNamespace(request=SimpleNamespace(url=target, method=method, resource_type='image'),
                                   abort=AsyncMock(), fulfill=AsyncMock())
        network.get.return_value = SimpleNamespace(status=404, body=b'private', content_type='image/png', render_headers=())
        row = request()
        await routes.route(row)
        row.fulfill.assert_awaited_once()
        network.transport.budget.remaining.assert_called_once()
        network.get.side_effect = ScopeError('NETWORK_FAILED')
        row = request()
        await routes.route(row)
        row.abort.assert_awaited_once()
        network.get.side_effect = ScopeError('ROBOTS_DENIED')
        row = request()
        await routes.route(row)
        row.abort.assert_awaited_once()
        n = network.get.await_count
        await routes.route(request(method='POST'))
        await routes.route(request('https://fixture.test/?secret=123'))
        self.assertEqual(network.get.await_count, n)
        data = routes.resource_evidence.snapshot()
        self.assertNotIn('private', repr(data))
        self.assertNotIn('secret', repr(data))
        self.assertEqual(routes.network_error, 1)
        self.assertEqual(routes.blocked, 3)
        self.assertIsNone(network.failure)
        obs = SimpleNamespace(outcome='OBSERVED_SCOPED', page_index=0, viewport=(390,844), dom={'resource_evidence':data})
        self.assertEqual({f.outcome for f in request_findings(obs)}, {'FAIL', 'WARN', 'NOT_RUN'})
