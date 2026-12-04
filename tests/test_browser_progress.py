import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from ax_web_inspector.browser_live import _inspect


class BrowserProgressTests(unittest.IsolatedAsyncioTestCase):
    async def test_no_unstarted_viewport_after_cancel(self):
        events, observations, responses, failures = [], [], {}, []
        cancelled = False
        def is_cancelled():
            return cancelled
        transport = SimpleNamespace(cancelled=is_cancelled, budget=SimpleNamespace(remaining=lambda: 5))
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
        self.assertEqual(events, ['Chromium 페이지 1/2 · 1280x720 검사 중'])
        self.assertEqual(failures, [{'page':0,'reason':'CANCELLED'}])
        self.assertEqual(browser.new_context.await_count, 2)
        browser.close.assert_awaited_once()
