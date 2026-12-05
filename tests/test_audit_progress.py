import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from ax_web_inspector.checks.performance_runner import audit_pages


class AuditProgressTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_measured_page_emits_progress(self):
        pages = ('https://fixture.test/', 'https://fixture.test/next', 'https://fixture.test/third')
        network = SimpleNamespace(plan=SimpleNamespace(pages=pages), transport=SimpleNamespace(cancelled=lambda: False), failure=None)
        events = []
        responses = {pages[0]:SimpleNamespace(status=404, content_type='text/html'), pages[1]:SimpleNamespace(status=200, content_type='text/html')}
        with patch('ax_web_inspector.checks.performance_runner._runtime', return_value=object()), patch('ax_web_inspector.checks.performance_runner._audit_page', new_callable=AsyncMock, return_value={'status':'MEASURED'}) as audit:
            rows = await audit_pages(None, network, None, responses, progress=events.append)
        self.assertEqual(events, ['Lighthouse 페이지 2/3 측정 중'])
        audit.assert_awaited_once()
        self.assertEqual([row['status'] for row in rows], ['NOT_RUN','MEASURED','NOT_RUN'])
