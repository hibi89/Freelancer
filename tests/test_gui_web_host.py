"""Host boundary regression using the real plan/profile and controlled worker."""
import tempfile
import unittest
from unittest.mock import patch
from ax_web_inspector import gui_web_host as host
from ax_web_inspector.scope import ScopeError


class WebHostTests(unittest.TestCase):
    def test_request_and_cancel(self):
        data = dict(package='STANDARD', mode='SCOPED_HTTP_PARTIAL', url='https://example.com/', pages='', resources='', approved=True, terms=True)
        def worker(events, cancelled, package, output, plan, mode, progress):
            progress('HTTP 페이지 1/1 검사 중')
            cancelled.wait(5)
            events.put({'status': 'CANCELLED', 'result': None, 'folder': None})
        with tempfile.TemporaryDirectory() as folder, patch.object(host, '_run_worker', worker):
            session = host.Session(folder)
            try:
                for invalid in (dict(data, approved='true'), dict(data, approved=False), dict(data, output='other'), dict(data, mode='other'), dict(data, package='INVALID')):
                    with self.assertRaises(ScopeError):
                        session.command('start', invalid)
                with self.assertRaises(ScopeError):
                    session.command('open_report')
                with self.assertRaisesRegex(ScopeError,'SCOPE_PREVIEW_REQUIRED'):
                    session.command('start',data)
                preview=session.command('preview_scope',dict(data,approved=False,terms=False))['scope_preview']
                self.assertEqual(preview['pages'],['https://example.com/'])
                self.assertEqual(preview['min_interval_seconds'],1)
                with self.assertRaisesRegex(ScopeError,'SCOPE_PREVIEW_REQUIRED'):
                    session.command('start',dict(data,pages='https://example.com/next'))
                self.assertTrue(session.command('start', data)['busy'])
                with self.assertRaises(ScopeError):
                    session.command('start', data)
                session.command('cancel')
                session.worker.join()
                self.assertEqual(session.poll()['status'], 'CANCELLED')
                self.assertFalse(session.snapshot()['report_ready'])
            finally:
                session.close()

    def test_completed_result_uses_actual_outcome_contract(self):
        data = dict(package='STANDARD', mode='SYNTHETIC_ONLY', url='', pages='', resources='', approved=False, terms=False)
        row = dict(req='R04', rule='http_status', page=0, outcome='FAIL', severity='HIGH', count=1, viewport='')
        def worker(events, cancelled, package, output, plan, mode, progress):
            events.put({'status': 'PARTIAL_SYNTHETIC_REPORT_SAVED', 'folder': None, 'result': {'package': package, 'mode': mode, 'page_count': 1, 'findings': [row]}})
        with tempfile.TemporaryDirectory() as folder, patch.object(host, '_run_worker', worker):
            session = host.Session(folder)
            try:
                session.command('start', data)
                session.worker.join()
                result = session.poll()
                self.assertEqual(result['summary']['counts'], {'FAIL': 1})
                self.assertEqual(result['summary']['findings'], [row])
                self.assertEqual(result['summary']['total_findings'], 1)
                self.assertFalse(result['report_ready'])
            finally:
                session.close()
