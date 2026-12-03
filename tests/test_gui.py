import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from ax_web_inspector.gui import InspectorApp, run_demo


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
                while not app.status.get().startswith(('PARTIAL_SYNTHETIC_REPORT_SAVED','EXECUTION_FAILED','REPORT_EXPORT_FAILED')) and time.monotonic()<until:
                    root.update();time.sleep(.03)
                self.assertTrue(app.status.get().startswith('PARTIAL_SYNTHETIC_REPORT_SAVED'),app.status.get())
                self.assertGreater(len(app.rows.get_children()),0)
                self.assertEqual(len(list(Path(d).glob('axwi-*/report.pdf'))),1)
        finally:
            if app.worker:app.worker.join(timeout=30)
            root.destroy()
