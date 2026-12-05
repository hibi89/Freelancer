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
            await cleanup_stage(close(), progress.append, 'fixture', grace=.005)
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
        async def driver():
            order.append('driver open')
            try:
                yield object()
            finally:
                order.append('driver close')

        with patch('ax_web_inspector.browser_live.DenyProxy', return_value=SimpleNamespace(listening=proxy)), patch('playwright.async_api.async_playwright', driver), patch('ax_web_inspector.browser_live._inspect', new=AsyncMock(side_effect=ScopeError('BROWSER_PAGE_TIMEOUT'))):
            _, _, failures, _ = await _run(transport, None, False, Mock())
        self.assertEqual(order, ['proxy open','driver open','driver close','proxy close'])
        self.assertEqual(failures, [{'page':0,'reason':'BROWSER_PAGE_TIMEOUT'}])
