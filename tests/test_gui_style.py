import os
import unittest
from ax_web_inspector.gui import InspectorApp


@unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
class LayoutTests(unittest.TestCase):
    def test_compact_tabs_and_scroll(self):
        import tkinter as tk
        root = tk.Tk()
        app = InspectorApp(root)
        try:
            root.geometry('720x500')
            root.update_idletasks()
            root.update()
            self.assertEqual(app.tabs.select(), str(app.settings_tab))
            self.assertEqual(len(app.tabs.tabs()), 2)
            self.assertTrue(app.start_button.winfo_ismapped())
            self.assertLessEqual(app.start_button.winfo_rooty() + app.start_button.winfo_height(), root.winfo_rooty() + root.winfo_height())
            self.assertTrue(app.settings_canvas.bbox('all'))
            app.settings_canvas.yview_moveto(1)
            root.update_idletasks()
            self.assertGreater(app.settings_canvas.yview()[0], 0)
            app.tabs.select(app.results_tab)
            root.update()
            self.assertTrue(app.rows.winfo_ismapped())
            # A mapped canvas child can still be outside the visible viewport.
            # Exercise keyboard-focus scrolling and check actual visible area.
            app.rows.event_generate('<FocusIn>')
            root.update()
            canvas = app.dashboard.canvas
            visible = min(app.rows.winfo_rooty() + app.rows.winfo_height(), canvas.winfo_rooty() + canvas.winfo_height()) - max(app.rows.winfo_rooty(), canvas.winfo_rooty())
            self.assertGreaterEqual(visible, 26)
            self.assertTrue(app.start_button.winfo_ismapped())
        finally:
            root.destroy()
