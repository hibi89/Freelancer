import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ax_web_inspector import installed_chrome as c
from ax_web_inspector import gui_runtime as g
from ax_web_inspector.scope import ScopeError


class InstalledChromeTests(unittest.TestCase):
    def fixture(self, root):
        exe = root / 'Google/Chrome/Application/chrome.exe'
        dll = exe.parent / '158.0.8127.107/chrome.dll'
        dll.parent.mkdir(parents=True)
        exe.write_bytes(b'exe fixture')
        dll.write_bytes(b'dll fixture')
        return exe, dll

    def test_official_paths_and_matching_signature_versions(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            exe, dll = self.fixture(root)
            with patch.object(c, '_known_install_roots', return_value=[root]), patch.object(c, '_signed_version', return_value='158.0.8127.107') as signature:
                self.assertEqual(c.locate_installed_chrome(), exe)
                self.assertEqual([call.args[0] for call in signature.call_args_list], [exe, dll])
                dll.unlink()
                with self.assertRaisesRegex(ScopeError, 'CHROME_INSTALL_UNVERIFIED'):
                    c.locate_installed_chrome()

    def test_invalid_signature_does_not_fall_back(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            self.fixture(root / 'first')
            self.fixture(root / 'second')
            with patch.object(c, '_known_install_roots', return_value=[root/'first', root/'second']), patch.object(c, '_signed_version', side_effect=ScopeError('CHROME_INSTALL_UNVERIFIED')) as sig:
                with self.assertRaisesRegex(ScopeError, 'CHROME_INSTALL_UNVERIFIED'):
                    c.locate_installed_chrome()
                self.assertEqual(sig.call_count, 1)

    def test_missing_and_version_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            with patch.object(c, '_known_install_roots', return_value=[root]):
                with self.assertRaisesRegex(ScopeError, 'CHROME_INSTALL_REQUIRED'):
                    c.locate_installed_chrome()
                self.fixture(root)
                with patch.object(c, '_signed_version', side_effect=['158.0.8127.107', '158.0.8127.108']):
                    with self.assertRaisesRegex(ScopeError, 'CHROME_INSTALL_UNVERIFIED'):
                        c.locate_installed_chrome()

    def test_reparse_or_symlink_not_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            exe, _ = self.fixture(root)
            original = root/'original.exe'
            exe.rename(original)
            try:
                exe.symlink_to(original)
            except OSError:
                self.skipTest('symlink unavailable')
            with patch.object(c, '_known_install_roots', return_value=[root]), patch.object(c, '_signed_version') as sig:
                with self.assertRaisesRegex(ScopeError, 'CHROME_INSTALL_UNVERIFIED'):
                    c.locate_installed_chrome()
                sig.assert_not_called()

    def test_installed_build_never_uses_development_override(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            exe, _ = self.fixture(root)
            with patch.object(g, 'browser_supply', return_value=c.INSTALLED), patch.object(g, 'locate_installed_chrome', return_value=exe), patch.dict(os.environ, {'AX_CHROMIUM': str(root/'other.exe')}), patch.object(g.shutil, 'which') as fallback:
                self.assertEqual(g.explicit_chromium(), exe)
                fallback.assert_not_called()
