import os
import tkinter as tk
from tkinter import ttk
import unittest
from ax_web_inspector.gui_shell import reserve_footer, mount_tabs, adaptive_wrap


@unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
class ShellTests(unittest.TestCase):
    def test_footer_and_notebook_remain_visible(self):
        root = tk.Tk()
        try:
            root.geometry('720x500')
            panel = ttk.Frame(root, padding=12); panel.pack(fill='both', expand=True)
            ttk.Label(panel, text='AX Web Inspector').pack(anchor='w')
            tabs = ttk.Notebook(panel)
            for name in ('Settings', 'Results'):
                tab = ttk.Frame(tabs); tabs.add(tab, text=name)
                ttk.Label(tab, text='Oversized child', width=150).pack()
                ttk.Treeview(tab, height=30).pack(fill='both', expand=True)
            footer = reserve_footer(panel)
            start = ttk.Button(footer, text='Start'); start.pack(anchor='w')
            label = ttk.Label(footer, text='Status ' * 30); label.pack(fill='x')
            adaptive_wrap(label, footer)
            mount_tabs(tabs)
            for size in ('940x660', '720x500', '650x480'):
                root.geometry(size); root.update_idletasks(); root.update()
                self.assertTrue(start.winfo_ismapped())
                self.assertTrue(tabs.winfo_ismapped())
                self.assertLessEqual(start.winfo_rooty()+start.winfo_height(), root.winfo_rooty()+root.winfo_height())
                self.assertLessEqual(int(label.cget('wraplength')), footer.winfo_width())
                tabs.select(1); root.update_idletasks()
                self.assertTrue(start.winfo_ismapped())
        finally:
            root.destroy()
