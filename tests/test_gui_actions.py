import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ax_web_inspector.gui_actions import HELP, report_folder
from ax_web_inspector.gui import InspectorApp

STATUS = 'PARTIAL_SYNTHETIC_REPORT_SAVED'


def create_run(parent):
    run = Path(parent) / ('axwi-' + 'a'*32)
    run.mkdir()
    files = dict.fromkeys(('index.html','report.pdf','result.json'), hashlib.sha256(b'fixture').hexdigest())
    for name in files:
        (run/name).write_text('fixture',encoding='utf-8')
    (run/'manifest.json').write_text(json.dumps(dict(status=STATUS,sale_approved=False,files=files)),encoding='utf-8')
    return run


class ReportFolderTests(unittest.TestCase):
    def test_valid_folder_and_failure_paths(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
            run = create_run(d)
            self.assertEqual(report_folder(run,d,STATUS),run.resolve())
            self.assertIsNone(report_folder(run,other,STATUS))
            self.assertIsNone(report_folder(run,d,'REPORT_EXPORT_FAILED'))
            (run/'report.pdf').unlink()
            self.assertIsNone(report_folder(run,d,STATUS))

    def test_malformed_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            run=create_run(d)
            (run/'manifest.json').write_text('[]',encoding='utf-8')
            self.assertIsNone(report_folder(run,d,STATUS))

    @unittest.skipUnless(os.environ.get('DISPLAY') or os.name=='nt','display unavailable')
    def test_real_tk_explicit_open_and_failed_run(self):
        import tkinter as tk
        root=tk.Tk();root.withdraw()
        app=InspectorApp(root)
        try:
            self.assertEqual(app.active_context, '실행 문맥 없음')
            with tempfile.TemporaryDirectory() as d:
                run=create_run(d)
                app.report_parent=Path(d)
                app.events.put({'status':STATUS,'folder':str(run),'result':{'findings':[]}})
                with patch('ax_web_inspector.gui.open_report_folder') as launch:
                    app.poll()
                    launch.assert_not_called()
                    self.assertEqual(str(app.open_button['state']),'normal')
                    app.open_button.invoke()
                    launch.assert_called_once_with(run.resolve())
                app.events.put({'status':'REPORT_EXPORT_FAILED','folder':str(run),'result':{'findings':[]}})
                app.poll()
                self.assertEqual(str(app.open_button['state']),'disabled')
                self.assertIn('실행 문맥 없음', app.progress_text.get())
                # The current help contract is a real, reusable, read-only
                # Toplevel, not the former messagebox implementation.
                from tkinter import ttk

                def descendants(widget):
                    for child in widget.winfo_children():
                        yield child
                        yield from descendants(child)

                with patch.object(app.messagebox, 'showinfo') as legacy:
                    app.help_button.invoke()
                    root.update_idletasks()
                    window = app.help_window
                    self.assertIsInstance(window, tk.Toplevel)
                    self.assertTrue(window.winfo_exists())
                    self.assertEqual(window.title(), 'AX Web Inspector — 사용 안내')
                    body = next(w for w in descendants(window) if isinstance(w, tk.Text))
                    self.assertEqual(body.cget('state'), 'disabled')
                    self.assertEqual(body.get('1.0', 'end-1c'), HELP)
                    app.help_button.invoke()
                    self.assertIs(app.help_window, window)
                    close = next(w for w in descendants(window) if isinstance(w, ttk.Button) and w.cget('text') == '닫기')
                    close.invoke()
                    self.assertFalse(window.winfo_exists())
                    app.help_button.invoke()
                    self.assertIsNot(app.help_window, window)
                    self.assertTrue(app.help_window.winfo_exists())
                    legacy.assert_not_called()
        finally:
            root.destroy()
