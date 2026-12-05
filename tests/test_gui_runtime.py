import os
from pathlib import Path
import queue
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch, MagicMock

from ax_web_inspector.gui_runtime import locate_chromium, runtime_information
from ax_web_inspector.gui import _run_worker
from ax_web_inspector.scope import ScopeError


class RuntimeTests(unittest.TestCase):
    def test_explicit_existing_and_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'chromium'
            path.touch()
            with patch.dict(os.environ, {'AX_CHROMIUM': str(path)}):
                self.assertEqual(locate_chromium(), str(path.resolve()))
                path.unlink()
                with self.assertRaisesRegex(ScopeError, 'CHROMIUM_PATH_INVALID'):
                    locate_chromium()

    def test_missing_default_runtime(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / 'missing'
            driver = MagicMock()
            driver.__enter__.return_value = SimpleNamespace(chromium=SimpleNamespace(executable_path=str(missing)))
            with patch('ax_web_inspector.gui_runtime.explicit_chromium', return_value=None), patch('playwright.sync_api.sync_playwright', return_value=driver):
                with self.assertRaisesRegex(ScopeError, 'CHROMIUM_RUNTIME_MISSING'):
                    locate_chromium()
                missing.touch()
                self.assertEqual(locate_chromium(), str(missing.resolve()))

    def test_missing_runtime_blocks_http_before_transport(self):
        events = queue.Queue()
        with patch('ax_web_inspector.gui.locate_chromium', side_effect=ScopeError('CHROMIUM_RUNTIME_MISSING')), patch('ax_web_inspector.gui.inspect_http') as scan:
            _run_worker(events, threading.Event(), 'STANDARD', '.', object(), 'SCOPED_HTTP_PARTIAL')
        scan.assert_not_called()
        self.assertEqual(events.get_nowait()['status'], 'CHROMIUM_RUNTIME_MISSING')

    def test_runtime_information_does_not_claim_diagnostic_readiness(self):
        import importlib.metadata
        with patch('ax_web_inspector.gui_runtime.importlib.metadata.version', return_value='1.64.0'):
            actual = runtime_information('158.0.8127.107')
        self.assertEqual(actual['ui_browser'], '158.0.8127.107')
        self.assertEqual(actual['playwright'], '1.64.0')
        self.assertEqual(actual['diagnostic_runtime'], 'NOT_VERIFIED')
        self.assertFalse(actual['release_approved'])
        with patch('ax_web_inspector.gui_runtime.importlib.metadata.version', side_effect=importlib.metadata.PackageNotFoundError('playwright')):
            missing = runtime_information('<script>invalid</script>')
        self.assertIsNone(missing['ui_browser'])
        self.assertIsNone(missing['playwright'])
