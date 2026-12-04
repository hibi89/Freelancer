import os
import tkinter as tk
import unittest
from tkinter import ttk
from ax_web_inspector.gui_settings import mount_settings
from ax_web_inspector.gui_style import configure_style, scrollable_settings


class Controller:
    def scope_changed(self, *_):
        self.approved.set(False)
        self.terms_checked.set(False)
        self.scope_preview.set('검사 범위 확인 · ' + self.mode.get())

    def choose(self):
        self.output.set('selected-folder')


@unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        configure_style(self.root)
        self.canvas, self.inner = scrollable_settings(self.root)
        self.app = Controller()
        self.split = mount_settings(self.app, self.inner, self.canvas, ('STANDARD', 'PREMIUM'))
        self.app.scope_changed()

    def tearDown(self):
        self.root.destroy()

    def test_layout_and_consent_keep_values(self):
        app, root = self.app, self.root
        self.assertEqual(app.package.get(), 'PREMIUM')
        self.assertEqual([b.cget('value') for b in app.package_cards], ['STANDARD', 'PREMIUM'])
        app.mode_buttons[1].invoke()
        app.url.set('https://example.com/')
        app.approved.set(True)
        app.terms_checked.set(True)
        for size, wide in (('1240x780', True), ('650x480', False), ('1240x780', True)):
            root.geometry(size); root.update()
            modes, scope = self.split.winfo_children()
            self.assertEqual(int(scope.grid_info()['column']), int(wide))
            self.assertEqual(int(scope.grid_info()['row']), int(not wide))
            self.assertTrue(app.approved.get() and app.terms_checked.get())
            self.assertEqual(app.url.get(), 'https://example.com/')
            self.assertLessEqual(scope.winfo_x() + scope.winfo_width(), self.split.winfo_width())
        app.additional_resources.set('https://example.com/a.js')
        self.assertFalse(app.approved.get() or app.terms_checked.get())

    def test_busy_and_focus_and_folder(self):
        app, root = self.app, self.root
        root.geometry('650x480'); root.update()
        line = next(w for w in self.inner.winfo_children() if isinstance(w, ttk.Frame) and any(isinstance(c, ttk.Button) for c in w.winfo_children()))
        button = next(c for c in line.winfo_children() if isinstance(c, ttk.Button))
        button.event_generate('<FocusIn>'); root.update()
        self.assertGreater(self.canvas.yview()[0], 0)
        button.invoke(); self.assertEqual(app.output.get(), 'selected-folder')
        app.settings_lock.set_busy(True)
        self.assertTrue(app.url_entry.instate(['disabled']))
        self.assertTrue(button.instate(['disabled']))
        app.settings_lock.set_busy(False)
        self.assertFalse(app.url_entry.instate(['disabled']))
        self.assertFalse(button.instate(['disabled']))

    def test_wheel_stays_in_settings_and_high_dpi(self):
        root = self.root
        root.geometry('650x480'); root.tk.call('tk', 'scaling', 2.0); root.update()
        self.canvas.yview_moveto(0); root.update()
        self.app.url_entry.event_generate('<MouseWheel>', delta=-120); root.update()
        self.assertGreater(self.canvas.yview()[0], 0)
        self.canvas.yview_moveto(0); root.update()
        self.canvas.event_generate('<Button-5>'); root.update()
        self.assertGreater(self.canvas.yview()[0], 0)
        before = self.canvas.yview()
        combo = ttk.Combobox(root, values=('a', 'b'), state='readonly')
        combo.pack(); root.update()
        before = self.canvas.yview()
        combo.event_generate('<MouseWheel>', delta=-120); root.update()
        self.assertEqual(self.canvas.yview(), before)
