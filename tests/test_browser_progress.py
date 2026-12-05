import unittest
import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from ax_web_inspector.browser_live import _inspect
from ax_web_inspector.scope import Budget, ScanPlan


class BrowserProgressTests(unittest.IsolatedAsyncioTestCase):
    async def test_no_unstarted_viewport_after_cancel(self):
        events, observations, responses, failures = [], [], {}, []
        cancelled = False
        def is_cancelled():
            return cancelled
        plan = ScanPlan('https://fixture.test/', True, True, request_seconds=5)
        transport = SimpleNamespace(cancelled=is_cancelled, plan=plan, budget=Budget(plan))
        network = SimpleNamespace(transport=transport, plan=SimpleNamespace(pages=('https://fixture.test/', 'https://fixture.test/next')))
        context = SimpleNamespace(new_page=AsyncMock(), close=AsyncMock())
        browser = SimpleNamespace(new_context=AsyncMock(return_value=context), close=AsyncMock())
        pw = SimpleNamespace(chromium=SimpleNamespace(launch=AsyncMock(return_value=browser)))
        proxy = SimpleNamespace(launch_options=lambda _: {}, verify=AsyncMock())
        routes = SimpleNamespace(install=AsyncMock(), retire=AsyncMock(), response=None)
        async def observe(*args):
            return object()
        # Cancel after the first completed observation, before the next viewport.
        def progress(value):
            events.append(value)
        class Observations(list):
            def append(self, value):
                nonlocal cancelled
                super().append(value)
                cancelled = True
        observations = Observations()
        with patch('ax_web_inspector.browser_live.PageRoutes', return_value=routes), patch('ax_web_inspector.browser_live._observe', side_effect=observe):
            await _inspect(pw, proxy, network, None, observations, responses, failures, Mock(), progress)
        self.assertEqual(len(observations), 1)
        self.assertEqual([s for s in events if s.startswith('Chromium 페이지')], ['Chromium 페이지 1/2 · 1280x720 검사 중'])
        self.assertIn('Chromium 프로세스 시작', events)
        self.assertTrue(any(s.startswith('Chromium 프로세스 완료') for s in events))
        self.assertEqual(failures, [{'page':0,'reason':'CANCELLED'}])
        self.assertEqual(browser.new_context.await_count, 2)
        browser.close.assert_awaited_once()

    async def test_slow_cleanup_waits_and_does_not_claim_success(self):
        from ax_web_inspector.browser_live import cleanup_stage
        from ax_web_inspector.scope import ScopeError
        done, progress = [], []

        async def close():
            await asyncio.sleep(.04)
            done.append(True)

        with self.assertRaisesRegex(ScopeError, 'BROWSER_CLEANUP_DELAYED'):
            await cleanup_stage(close(), progress.append, 'fixture', grace=.005, completion_limit=.01)
        self.assertEqual(done, [True])
        self.assertEqual(len(progress), 1)

    async def test_external_cancellation_does_not_abandon_cleanup(self):
        from ax_web_inspector.browser_live import cleanup_stage
        started, release = asyncio.Event(), asyncio.Event()
        done = []

        async def close():
            started.set()
            await release.wait()
            done.append(True)

        task = asyncio.create_task(cleanup_stage(close(), lambda _: None, 'fixture'))
        await started.wait()
        task.cancel()
        await asyncio.sleep(.005)
        self.assertFalse(task.done())
        task.cancel()
        release.set()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(done, [True])

    async def test_page_prepare_timeout_stops_and_closes_browser(self):
        plan = ScanPlan('https://fixture.test/', True, True)
        budget = Mock(spec=Budget)
        budget.started = __import__('time').monotonic()
        budget.remaining.return_value = .02
        transport = SimpleNamespace(cancelled=lambda:False, plan=plan, budget=budget)
        network = SimpleNamespace(transport=transport, plan=plan, failure=None)

        async def hang():
            await asyncio.sleep(2)

        context = SimpleNamespace(new_page=AsyncMock(side_effect=hang), close=AsyncMock())
        browser = SimpleNamespace(new_context=AsyncMock(return_value=context), close=AsyncMock())
        pw = SimpleNamespace(chromium=SimpleNamespace(launch=AsyncMock(return_value=browser)))
        proxy = SimpleNamespace(launch_options=lambda _: {}, verify=AsyncMock())
        failures = []
        with patch('ax_web_inspector.browser_live.PageRoutes') as routes:
            await _inspect(pw, proxy, network, None, [], {}, failures, Mock())
        self.assertEqual(failures, [{'page':0,'reason':'BROWSER_PAGE_TIMEOUT'}])
        self.assertEqual(browser.new_context.await_count, 2)
        self.assertEqual(context.close.await_count, 2)
        routes.assert_not_called()
        browser.close.assert_awaited_once()

    async def test_proxy_retires_after_driver_even_on_failure(self):
        from ax_web_inspector.browser_live import _run
        from ax_web_inspector.scope import ScopeError
        order = []
        transport = SimpleNamespace(cancelled=lambda:False, plan=object())

        @asynccontextmanager
        async def proxy():
            order.append('proxy open')
            try:
                yield object()
            finally:
                order.append('proxy close')

        @asynccontextmanager
        async def driver(**_):
            order.append('driver open')
            try:
                yield SimpleNamespace(job=None)
            finally:
                order.append('driver close')

        with patch('ax_web_inspector.browser_live.DenyProxy', return_value=SimpleNamespace(listening=proxy)), patch('ax_web_inspector.browser_live.managed_playwright', driver), patch('ax_web_inspector.browser_live._inspect', new=AsyncMock(side_effect=ScopeError('BROWSER_PAGE_TIMEOUT'))):
            _, _, failures, _ = await _run(transport, None, False, Mock())
        self.assertEqual(order, ['proxy open','driver open','driver close','proxy close'])
        self.assertEqual(failures, [{'page':0,'reason':'BROWSER_PAGE_TIMEOUT'}])

    async def test_cleanup_failure_preserves_single_page_coverage(self):
        from ax_web_inspector.browser_live import _run
        from ax_web_inspector.scope import ScopeError
        transport = SimpleNamespace(cancelled=lambda:False, plan=object())
        progress = []

        @asynccontextmanager
        async def manager():
            yield object()

        @asynccontextmanager
        async def driver(**_):
            yield SimpleNamespace(job=None)

        async def inspect(pw, proxy, network, executable, observations, responses, failures, record, progress, *, owner=None):
            failures.append({'page':0,'reason':'BROWSER_PAGE_TIMEOUT'})
            raise ScopeError('BROWSER_CLEANUP_DELAYED')

        with patch('ax_web_inspector.browser_live.DenyProxy', return_value=SimpleNamespace(listening=manager)), patch('ax_web_inspector.browser_live.managed_playwright', driver), patch('ax_web_inspector.browser_live._inspect', inspect):
            _, _, failures, _ = await _run(transport, None, False, Mock(), progress.append)
        self.assertEqual(failures, [{'page':0,'reason':'BROWSER_PAGE_TIMEOUT'}])
        self.assertTrue(any('최초 실패 사유 보존' in line for line in progress))

    async def test_lighthouse_cleanup_failure_stops_subsequent_pages(self):
        from ax_web_inspector.checks.performance_runner import audit_pages
        from ax_web_inspector.scope import ScopeError
        urls = ('https://fixture.test/a', 'https://fixture.test/b')
        network = SimpleNamespace(plan=SimpleNamespace(pages=urls), transport=SimpleNamespace(cancelled=lambda:False), failure=None)
        responses = {u:SimpleNamespace(status=200, content_type='text/html') for u in urls}
        for reason in ('LIGHTHOUSE_CLEANUP_DELAYED', 'LIGHTHOUSE_CLEANUP_FAILED', 'LIGHTHOUSE_PROFILE_CLEANUP_FAILED'):
            with self.subTest(reason=reason), patch('ax_web_inspector.checks.performance_runner._runtime', return_value=object()), patch('ax_web_inspector.checks.performance_runner._audit_page', new_callable=AsyncMock) as audit:
                audit.side_effect = ScopeError(reason)
                rows = await audit_pages(None, network, None, responses)
                self.assertEqual([r['status'] for r in rows], ['ERROR','NOT_RUN'])
                self.assertEqual(rows[0]['reason'], reason)
                self.assertEqual(rows[1]['reason'], 'LIGHTHOUSE_PREVIOUS_CLEANUP_FAILED')
                audit.assert_awaited_once()

    async def test_cleanup_warning_before_completion_allowance(self):
        from ax_web_inspector.browser_live import cleanup_stage
        progress = []
        async def close():
            await asyncio.sleep(.025)
            return 'closed'
        self.assertEqual(await cleanup_stage(close(), progress.append, 'fixture', grace=.005, completion_limit=1), 'closed')
        self.assertEqual(len(progress), 2)

    async def test_lighthouse_resource_close_failure_and_timeout(self):
        from ax_web_inspector.checks.performance_runner import _close_audit_resource
        from ax_web_inspector.scope import ScopeError
        progress = []
        await _close_audit_resource(asyncio.sleep(.005), 'fixture', progress.append)
        self.assertEqual(len(progress), 2)
        async def broken():
            raise OSError('fixture')
        with self.assertRaisesRegex(ScopeError, 'LIGHTHOUSE_CLEANUP_FAILED'):
            await _close_audit_resource(broken(), 'fixture', progress.append)
        with patch('ax_web_inspector.checks.performance_runner.AUDIT_CLOSE_LIMIT', .005):
            with self.assertRaisesRegex(ScopeError, 'LIGHTHOUSE_CLEANUP_DELAYED'):
                await _close_audit_resource(asyncio.sleep(1), 'fixture', progress.append)

    async def test_lighthouse_context_closed_on_success_and_route_failure(self):
        from ax_web_inspector.checks.performance_runner import _run_audit
        from ax_web_inspector.scope import ScopeError
        order = []
        async def goto(*args, **kwargs):
            order.append('blank')
        async def close():
            order.append('context close')
        async def retire(*args):
            order.append('retire')
        async def prepare(*args):
            order.append('prepare')
        page = SimpleNamespace(goto=AsyncMock(side_effect=goto))
        context = SimpleNamespace(pages=[page], close=AsyncMock(side_effect=close))
        browser = SimpleNamespace(new_context=AsyncMock(return_value=context))
        proxy = SimpleNamespace(verify=AsyncMock())
        network = SimpleNamespace(failure=None)
        response = SimpleNamespace(final_url='https://fixture.test/')
        routes = SimpleNamespace(error=None, response=response, blocked=0, network_error=0, http_errors=[], install=AsyncMock(), retire=AsyncMock(side_effect=retire))
        prefix = 'ax_web_inspector.checks.performance_runner.'
        with (patch(prefix+'PageRoutes', return_value=routes),
              patch(prefix+'_prepare_audit_page', side_effect=prepare) as prepare_page,
              patch(prefix+'_node', new=AsyncMock(return_value=b'fixture')) as node,
              patch(prefix+'_parse', return_value={'fixture':True})):
            row = await _run_audit(browser, 'ws://fixture', proxy, network, None, 0, response)
            self.assertEqual(row['status'], 'MEASURED')
            self.assertEqual(order, ['prepare','retire','blank','context close'])
            order.clear()
            node.reset_mock()
            prepare_page.reset_mock()
            routes.install.side_effect = ScopeError('INSTALL_FAILED')
            with self.assertRaisesRegex(ScopeError, 'INSTALL_FAILED'):
                await _run_audit(browser, 'ws://fixture', proxy, network, None, 0, response)
            node.assert_not_awaited()
            prepare_page.assert_not_awaited()
        self.assertEqual(order, ['retire','blank','context close'])
