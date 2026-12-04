import unittest
from unittest.mock import patch
from ax_web_inspector.gui import _run_scoped
from ax_web_inspector.scope import ScopeError


class RuntimeCallTests(unittest.TestCase):
    def test_gui_denies_missing_runtime_before_browser(self):
        for package in ('DELUXE','PREMIUM'):
            with patch('ax_web_inspector.gui.require_package'), patch('ax_web_inspector.gui.preflight', return_value='local-chromium'), patch('ax_web_inspector.checks.performance_runner.preflight_lighthouse', side_effect=ScopeError('LIGHTHOUSE_RUNTIME_MISSING')), patch('ax_web_inspector.gui.inspect_browser') as scan:
                with self.assertRaisesRegex(ScopeError,'LIGHTHOUSE_RUNTIME_MISSING'):
                    _run_scoped(package, '.', object(), lambda:False, browser=True)
                scan.assert_not_called()

    def test_gui_standard_does_not_need_lighthouse(self):
        with patch('ax_web_inspector.gui.require_package'), patch('ax_web_inspector.gui.preflight', return_value='local-chromium'), patch('ax_web_inspector.checks.performance_runner.preflight_lighthouse') as probe, patch('ax_web_inspector.gui.inspect_browser', return_value={'coverage':{'cancelled':True}}) as scan:
            result = _run_scoped('STANDARD','.',object(),lambda:False,browser=True)
            probe.assert_not_called()
            scan.assert_called_once()
            self.assertEqual(result['status'],'CANCELLED')

    def test_cancel_after_preflight_blocks_browser(self):
        flags=iter((False, True))
        with patch('ax_web_inspector.gui.require_package'), patch('ax_web_inspector.gui.preflight', return_value='local-chromium'), patch('ax_web_inspector.checks.performance_runner.preflight_lighthouse') as probe, patch('ax_web_inspector.gui.inspect_browser') as scan:
            result = _run_scoped('DELUXE','.',object(),lambda:next(flags),browser=True)
            probe.assert_called_once()
            scan.assert_not_called()
            self.assertEqual(result['status'],'CANCELLED')
