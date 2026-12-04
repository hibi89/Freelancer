import os
import tkinter as tk
from tkinter import ttk
import unittest
from ax_web_inspector.gui_shell import mount_action_bar, reserve_footer, mount_tabs, adaptive_wrap
from ax_web_inspector.gui_style import configure_style


@unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
class ActionBarTests(unittest.TestCase):
    def test_actions_reflow_and_preserve_state(self):
        root = tk.Tk()
        try:
            configure_style(root)
            panel = ttk.Frame(root, padding=12); panel.pack(fill='both', expand=True)
            footer = reserve_footer(panel)
            called = []
            buttons = mount_action_bar(footer, lambda: called.append('start'), lambda: called.append('cancel'),
                                       lambda: called.append('open'), lambda: called.append('help'))
            label = ttk.Label(footer, text='진단 상태 및 경과 시간 ' * 5, wraplength=200)
            label.pack(fill='x'); adaptive_wrap(label, footer)
            tabs = ttk.Notebook(panel); tabs.add(ttk.Frame(tabs), text='설정'); mount_tabs(tabs)
            for width in (1240, 650, 400, 1240):
                root.geometry(f'{width}x480'); root.update()
                for button in buttons:
                    self.assertTrue(button.winfo_ismapped())
                    self.assertLessEqual(button.winfo_rootx() + button.winfo_width(), root.winfo_rootx() + root.winfo_width())
                self.assertTrue(tabs.winfo_ismapped())
                self.assertTrue(buttons[1].instate(['disabled']))
                self.assertTrue(buttons[2].instate(['disabled']))
                self.assertLessEqual(int(label.cget('wraplength')), footer.winfo_width())
                buttons[0].invoke(); buttons[3].invoke()
                self.assertEqual(called[-2:], ['start', 'help'])
            buttons[1].state(['!disabled']); buttons[2].state(['!disabled'])
            root.geometry('400x480'); root.update()
            buttons[1].invoke(); buttons[2].invoke()
            self.assertEqual(called[-2:], ['cancel', 'open'])
        finally:
            root.destroy()
