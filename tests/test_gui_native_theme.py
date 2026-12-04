import os
import unittest
import tkinter as tk
from tkinter import ttk
from ax_web_inspector.gui_style import configure_style, FIELD, TEXT, scrollable_settings, bind_settings_focus
from ax_web_inspector.gui_shell import mount_workspace, mount_navigation, mount_tabs, reserve_footer
from ax_web_inspector.gui_packages import mount_package_cards


@unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
class NativeThemeTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        configure_style(self.root)

    def tearDown(self):
        self.root.destroy()

    def test_theme_and_compact_focus(self):
        root = self.root
        style = ttk.Style(root)
        self.assertEqual(style.lookup('TEntry', 'fieldbackground'), FIELD)
        self.assertEqual(style.lookup('Treeview', 'foreground'), TEXT)
        frame = ttk.Frame(root); frame.pack(fill='both', expand=True)
        canvas, inner = scrollable_settings(frame)
        for _ in range(25):
            ttk.Entry(inner).pack(fill='x', pady=3)
        bind_settings_focus(canvas, inner)
        root.geometry('650x480'); root.update()
        inner.winfo_children()[-1].event_generate('<FocusIn>'); root.update()
        self.assertGreater(canvas.yview()[0], 0)

    def test_sidebar_and_footer(self):
        root = self.root
        panel = ttk.Frame(root, padding=12); panel.pack(fill='both', expand=True)
        workspace, sidebar = mount_workspace(panel)
        tabs = ttk.Notebook(workspace)
        a, b = ttk.Frame(tabs), ttk.Frame(tabs)
        tabs.add(a, text='Settings'); tabs.add(b, text='Results')
        footer = reserve_footer(workspace)
        start = ttk.Button(footer, text='Start'); start.pack(anchor='w')
        mount_tabs(tabs)
        buttons = mount_navigation(sidebar, tabs, a, b)
        for size, visible in (('1240x780', True), ('720x500', False), ('650x480', False), ('1240x780', True)):
            root.geometry(size); root.update()
            self.assertEqual(bool(sidebar.winfo_ismapped()), visible)
            self.assertTrue(start.winfo_ismapped())
            self.assertTrue(tabs.winfo_ismapped())
            if visible:
                buttons[1][1].invoke(); root.update()
                self.assertEqual(tabs.select(), str(b))
                self.assertEqual(buttons[1][1]['style'], 'AX.Primary.TButton')
                buttons[0][1].invoke(); root.update()
                self.assertEqual(tabs.select(), str(a))

    def test_package_cards_use_profile_and_variable(self):
        root = self.root
        parent = ttk.Frame(root); parent.pack(fill='both', expand=True)
        package = tk.StringVar(value='STANDARD')
        buttons = mount_package_cards(parent, package, ('STANDARD', 'DELUXE'))
        self.assertEqual([b.cget('value') for b in buttons], ['STANDARD', 'DELUXE'])
        observed = []
        package.trace_add('write', lambda *_: observed.append(package.get()))
        for width in (900, 450, 900):
            root.geometry(f'{width}x480'); root.update()
            buttons[1].invoke(); root.update()
            self.assertEqual(package.get(), 'DELUXE')
            self.assertTrue(all(b.winfo_ismapped() for b in buttons))
            buttons[0].invoke()
        self.assertIn('DELUXE', observed)
