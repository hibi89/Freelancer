import os
import tkinter as tk
from tkinter import ttk
import unittest
from ax_web_inspector.gui_controls import SettingsLock, mount_modes, run_context, guidance_for, MODES
from ax_web_inspector.gui_style import configure_style


class GuidanceTests(unittest.TestCase):
    def test_fixed_safe_messages(self):
        self.assertIn('권한', guidance_for('APPROVAL_REQUIRED'))
        self.assertIn('같은 출처', guidance_for('PAGE_SCOPE_DENIED'))
        self.assertIn('우회하지', guidance_for('BROWSER_ADMIN_POLICY_BLOCKED'))
        self.assertNotIn('private-secret', guidance_for('private-secret'))
        self.assertEqual(guidance_for('TEST', {'TEST': 'known'}), 'known')

    def test_context_is_selected_mode_not_score_or_url(self):
        for code, label, _ in MODES:
            self.assertEqual(run_context('PREMIUM', code), 'PREMIUM · ' + label)
        self.assertNotIn('secret', run_context('secret', 'secret'))


@unittest.skipUnless(os.environ.get('DISPLAY') or os.name == 'nt', 'display unavailable')
class WidgetTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        configure_style(self.root)

    def tearDown(self):
        self.root.destroy()

    def test_mode_buttons_use_exact_backend_values(self):
        value = tk.StringVar(value='SYNTHETIC_ONLY')
        buttons = mount_modes(self.root, value)
        for button, (code, _, _) in zip(buttons, MODES):
            button.invoke()
            self.assertEqual(value.get(), code)

    def test_busy_lock_restores_readonly_and_disabled(self):
        frame = ttk.Frame(self.root); frame.pack()
        nested = ttk.Frame(frame); nested.pack()
        entry = ttk.Entry(nested); entry.pack()
        combo = ttk.Combobox(frame, state='readonly', values=('one',)); combo.pack()
        disabled = ttk.Button(frame, state='disabled'); disabled.pack()
        mode = tk.StringVar(value='SYNTHETIC_ONLY')
        modes = mount_modes(frame, mode)
        consent = tk.BooleanVar(value=False)
        check = ttk.Checkbutton(frame, variable=consent); check.pack()
        outside = ttk.Button(self.root); outside.pack()
        lock = SettingsLock(frame)
        lock.set_busy(True); lock.set_busy(True)
        for widget in (entry, combo, disabled, check, *modes):
            self.assertTrue(widget.instate(['disabled']))
        self.assertFalse(outside.instate(['disabled']))
        modes[1].invoke(); check.invoke()
        self.assertEqual(mode.get(), 'SYNTHETIC_ONLY')
        self.assertFalse(consent.get())
        lock.set_busy(False); lock.set_busy(False)
        self.assertTrue(combo.instate(['readonly']))
        self.assertTrue(disabled.instate(['disabled']))
        self.assertFalse(entry.instate(['disabled']))
        self.assertFalse(check.instate(['disabled']))
        modes[1].invoke(); check.invoke()
        self.assertEqual(mode.get(), 'SCOPED_HTTP_PARTIAL')
        self.assertTrue(consent.get())
