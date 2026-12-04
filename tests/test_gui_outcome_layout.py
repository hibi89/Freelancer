import os
import tkinter as tk
from tkinter import ttk
import unittest
from ax_web_inspector.gui_visuals import OutcomeStrip


@unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
class OutcomeLayoutTests(unittest.TestCase):
    def test_large_font_and_narrow_width_keep_all_actions_readable(self):
        root = tk.Tk()
        try:
            root.tk.call('tk', 'scaling', 2.0)
            style = ttk.Style(root)
            style.theme_use('clam')
            style.configure('TButton', padding=(8, 5))
            canvas = tk.Canvas(root)
            canvas.pack(fill='both', expand=True)
            inner = ttk.Frame(canvas, padding=12)
            window = canvas.create_window(0, 0, anchor='nw', window=inner)
            canvas.bind('<Configure>', lambda event: canvas.itemconfigure(window, width=event.width))
            selected = []
            strip = OutcomeStrip(inner, selected.append)
            strip.pack(fill='x')
            strip.update_counts([{'outcome': 'NOT_RUN'}] * 12345, True)
            for width in (1000, 650, 400, 1000):
                root.geometry(f'{width}x480')
                root.update()
                for key, button in strip.buttons.items():
                    self.assertTrue(button.winfo_ismapped(), key)
                    self.assertGreaterEqual(button.winfo_width(), button.winfo_reqwidth(), key)
                    self.assertLessEqual(button.winfo_x() + button.winfo_width(), strip.winfo_width(), key)
                    button.invoke()
                    self.assertEqual(selected[-1], key)
            strip.update_counts([], False)
            root.update()
            self.assertTrue(all(b.instate(['disabled']) for b in strip.buttons.values()))
        finally:
            root.destroy()
