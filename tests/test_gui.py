import os
import gc
import shutil
import tempfile
import time
import unittest
import queue
import threading
from unittest.mock import patch
from pathlib import Path
from ax_web_inspector.gui import InspectorApp, run_demo


class WorkerFailureTests(unittest.TestCase):
    def test_worker_preserves_safe_failure_code_and_redacts_other_errors(self):
        from ax_web_inspector.gui import _run_worker
        from ax_web_inspector.scope import ScopeError

        for exception, expected in ((ScopeError('CHROMIUM_PATH_INVALID'), 'CHROMIUM_PATH_INVALID'),
                                    (ScopeError('private-url-secret'), 'EXECUTION_FAILED'),
                                    (RuntimeError('private-url-secret'), 'EXECUTION_FAILED')):
            events = queue.Queue()
            with self.subTest(expected=expected), patch('ax_web_inspector.gui.run_demo', side_effect=exception):
                _run_worker(events, threading.Event(), 'STANDARD', '', None, 'SYNTHETIC_ONLY')
            self.assertEqual(events.get_nowait(), {'status':expected, 'result':None, 'folder':None})


@unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'),'Chromium missing')
class GuiTests(unittest.TestCase):
    def test_cancel_no_output(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_demo('PREMIUM',d,lambda:True)['status'],'CANCELLED')
            self.assertEqual(list(Path(d).iterdir()),[])

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','display unavailable')
    def test_real_gui_worker(self):
        import tkinter as tk
        root=tk.Tk();root.withdraw()
        try:
            app=InspectorApp(root)
            with tempfile.TemporaryDirectory() as d:
                app.output.set(d);app.package.set('STANDARD');app.start_button.invoke()
                until=time.monotonic()+30
                while app.worker is not None and time.monotonic()<until:
                    root.update();time.sleep(.03)
                self.assertIsNone(app.worker)
                self.assertEqual(app.saved_status,'PARTIAL_SYNTHETIC_REPORT_SAVED')
                self.assertIsNotNone(app.saved_folder)
                self.assertIn('저장 완료',app.status.get())
                self.assertGreater(len(app.rows.get_children()),0)
                self.assertEqual(len(list(Path(d).glob('axwi-*/report.pdf'))),1)
        finally:
            if app.worker:app.worker.join(timeout=30)
            root.destroy()
            del app, root
            gc.collect()

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','display unavailable')
    def test_http_gui_consent_and_partial_report(self):
        import tkinter as tk
        from unittest.mock import patch
        from ax_web_inspector.scope import Response
        root=tk.Tk();root.withdraw()
        try:
            app=InspectorApp(root)
            with tempfile.TemporaryDirectory() as d, patch('ax_web_inspector.static_scan.ScopedTransport.fetch',return_value=Response(200,b'<title>Fixture</title>',None,'text/html')) as fetch:
                app.mode.set('SCOPED_HTTP_PARTIAL');app.url.set('https://example.com/');app.output.set(d)
                app.start_button.invoke()
                self.assertEqual(app.status.get(),'APPROVAL_REQUIRED')
                fetch.assert_not_called()
                app.approved.set(True);app.terms_checked.set(True);app.start_button.invoke()
                until=time.monotonic()+30
                while app.worker is not None and time.monotonic()<until:
                    root.update();time.sleep(.03)
                self.assertIsNone(app.worker)
                self.assertEqual(app.saved_status,'PARTIAL_HTTP_REPORT_SAVED')
                self.assertIsNotNone(app.saved_folder)
                self.assertIn('저장 완료',app.status.get())
                self.assertEqual(fetch.call_count,1)
                self.assertGreater(len(app.rows.get_children()),0)
                self.assertEqual(len(list(Path(d).glob('axwi-*/report.pdf'))),1)
        finally:
            if app.worker:app.worker.join(timeout=30)
            root.destroy()
            del app, root
            gc.collect()

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','display unavailable')
    def test_scope_change_invalidates_consent_and_multiple_pages(self):
        import tkinter as tk
        from unittest.mock import patch
        from ax_web_inspector.scope import Response
        root=tk.Tk();root.withdraw()
        try:
            app=InspectorApp(root)
            with tempfile.TemporaryDirectory() as d, patch('ax_web_inspector.static_scan.ScopedTransport.fetch',return_value=Response(200,b'<title>Fixture</title>',None,'text/html')) as fetch:
                app.output.set(d);app.mode.set('SCOPED_HTTP_PARTIAL');app.url.set('https://example.com/')
                app.approved.set(True);app.terms_checked.set(True)
                app.additional_pages.set('https://example.com/about https://example.com/help')
                self.assertFalse(app.approved.get());self.assertFalse(app.terms_checked.get())
                self.assertIn('3페이지',app.scope_preview.get())
                app.start_button.invoke();fetch.assert_not_called()
                app.additional_pages.set('https://other.example/about')
                app.approved.set(True);app.terms_checked.set(True);app.start_button.invoke()
                self.assertEqual(app.status.get(),'PAGE_SCOPE_DENIED');fetch.assert_not_called()
                app.additional_pages.set('https://example.com/about https://example.com/help')
                app.approved.set(True);app.terms_checked.set(True);app.start_button.invoke()
                until=time.monotonic()+30
                while app.worker is not None and time.monotonic()<until:
                    root.update();time.sleep(.03)
                self.assertIsNone(app.worker)
                self.assertEqual(app.saved_status,'PARTIAL_HTTP_REPORT_SAVED')
                self.assertIsNotNone(app.saved_folder)
                self.assertIn('저장 완료',app.status.get())
                self.assertEqual(fetch.call_count,3)
                self.assertFalse(app.approved.get());self.assertFalse(app.terms_checked.get())
        finally:
            if app.worker:app.worker.join(timeout=30)
            root.destroy()
            del app, root
            gc.collect()
