import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch


class LauncherTests(unittest.TestCase):
    def test_dispatch_and_preserve_scope_arguments(self):
        path = Path(__file__).resolve().parents[1] / 'packaging' / 'launcher.py'
        spec = importlib.util.spec_from_file_location('axwi_launcher', path)
        launcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(launcher)
        gui = types.ModuleType('ax_web_inspector.gui')
        scan = types.ModuleType('ax_web_inspector.static_scan')
        web = types.ModuleType('ax_web_inspector.gui_web_host')
        package = types.ModuleType('ax_web_inspector')
        package.__path__ = []
        gui.main = Mock(return_value=0)
        scan.main = Mock(return_value=2)
        web.main = Mock(return_value=0)
        with patch.dict(sys.modules, {'ax_web_inspector':package, 'ax_web_inspector.gui':gui,
                                      'ax_web_inspector.static_scan':scan, 'ax_web_inspector.gui_web_host':web}):
            args = ['--development-partial','--authorized','--terms-checked','--package','DELUXE',
                    '--browser','--url','https://fixture.test/','--output','.']
            self.assertEqual(launcher.main(['--scan', *args]), 2)
            scan.main.assert_called_once_with(args)
            gui.main.assert_not_called()
            self.assertEqual(launcher.main(['--self-test','--output','.']), 0)
            gui.main.assert_called_once_with(['--self-test','--output','.'])
            self.assertEqual(launcher.main([]), 0)
            web.main.assert_called_once_with([])
            self.assertEqual(launcher.main(['--web-ui','--output','.']),0)
            self.assertEqual(web.main.call_args.args, (['--output','.'],))
            self.assertEqual(launcher.main(['--native-ui']),0)
            self.assertEqual(gui.main.call_args.args, ([],))
            self.assertEqual(launcher.main(['--self-test-full','--output','.']),0)
            self.assertEqual(gui.main.call_args.args, (['--self-test-full','--output','.'],))
            self.assertEqual(launcher.main(['--scan']), 2)
            self.assertEqual(scan.main.call_args.args, ([],))
