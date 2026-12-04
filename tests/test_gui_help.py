import os
import tkinter as tk
from tkinter import ttk
import unittest
from ax_web_inspector.gui_help import show_guide


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


@unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
class HelpTests(unittest.TestCase):
    def test_readonly_scrollable_guide_reused_and_closed(self):
        root = tk.Tk()
        try:
            guide = '검사 권한을 확인하십시오.\n' * 100
            window = show_guide(root, None, guide)
            root.update()
            self.assertIs(show_guide(root, window, guide), window)
            body = next(w for w in descendants(window) if isinstance(w, tk.Text))
            self.assertEqual(body.cget('state'), 'disabled')
            self.assertEqual(body.get('1.0', 'end-1c'), guide)
            window.geometry('420x300'); root.update()
            self.assertLess(body.yview()[1], 1)
            body.yview_moveto(1); root.update()
            self.assertGreater(body.yview()[0], 0)
            close = next(w for w in descendants(window) if isinstance(w, ttk.Button))
            close.invoke(); root.update()
            self.assertFalse(window.winfo_exists())
            reopened = show_guide(root, window, guide)
            root.update()
            self.assertTrue(reopened.winfo_exists())
        finally:
            root.destroy()
