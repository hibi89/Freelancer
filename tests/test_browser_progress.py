import unittest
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
