"""Host boundary regression using the real plan/profile and controlled worker."""
import tempfile
import unittest
from unittest.mock import patch
from ax_web_inspector import gui_web_host as host
from ax_web_inspector.scope import ScopeError


class WebHostTests(unittest.TestCase):
    def test_request_and_cancel(self):
        data = dict(package='STANDARD', mode='SCOPED_HTTP_PARTIAL', url='https://example.com/', pages='', resources='', approved=True, terms=True)
        def worker(events, cancelled, package, output, plan, mode):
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
                self.assertTrue(session.command('start', data)['busy'])
                with self.assertRaises(ScopeError):
                    session.command('start', data)
                session.command('cancel')
                session.worker.join()
                self.assertEqual(session.poll()['status'], 'CANCELLED')
                self.assertFalse(session.snapshot()['report_ready'])
            finally:
                session.close()
