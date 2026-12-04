import os
import queue
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from ax_web_inspector.gui import InspectorApp, _run_worker
from ax_web_inspector.orchestrator_profile import allowed_packages

RESULT = {'findings': [dict(req='R05', rule='console_error', page=0, viewport='390x844', outcome='WARN', severity='MEDIUM', count=1)]}


class ProgressTests(unittest.TestCase):
    def test_worker_reports_real_stages(self):
        events, progress = queue.Queue(), []
        package = allowed_packages()[0]
        with patch('ax_web_inspector.gui.preflight', return_value=None), \
             patch('ax_web_inspector.gui.inspect_fixture', return_value=RESULT), \
             patch('ax_web_inspector.gui.export_report', return_value=('output', {'status':'PARTIAL_SYNTHETIC_REPORT_SAVED'})):
            _run_worker(events, threading.Event(), package, 'output', None, 'SYNTHETIC_ONLY', progress.append)
        self.assertEqual(progress, ['런타임 사전 점검', '합성 Chromium 진단', 'HTML / PDF / JSON 생성'])
        self.assertEqual(events.get_nowait()['result'], RESULT)

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
    def test_real_gui_worker_progress_and_results(self):
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        app = InspectorApp(root)
        try:
            with tempfile.TemporaryDirectory() as directory, \
                 patch('ax_web_inspector.gui.preflight', return_value=None), \
                 patch('ax_web_inspector.gui.inspect_fixture', return_value=RESULT), \
                 patch('ax_web_inspector.gui.export_report', return_value=(directory, {'status':'PARTIAL_SYNTHETIC_REPORT_SAVED'})):
                app.output.set(directory)
                app.start_button.invoke()
                deadline = time.monotonic() + 5
                while app.worker is not None and time.monotonic() < deadline:
                    root.update()
                    time.sleep(.02)
                self.assertIsNone(app.worker)
                self.assertIn('실행 종료', app.progress_text.get())
                self.assertEqual(len(app.rows.get_children()), 1)
                self.assertIn('WARN 1', app.dashboard.summary.get())
                self.assertEqual(str(app.start_button['state']), 'normal')
        finally:
            if app.worker:
                app.worker.join(timeout=5)
            root.destroy()
