import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile
import zipfile
import subprocess
import sys

from ax_web_inspector.gui_web_asset import read_web_html, MAX_HTML_BYTES
from ax_web_inspector.scope import ScopeError
from ax_web_inspector import gui_web_host as host


class WebAssetTests(unittest.TestCase):
    def test_asset_and_size_rejection(self):
        self.assertIn('AX Web Inspector', read_web_html())
        with tempfile.TemporaryDirectory() as d, patch('ax_web_inspector.gui_web_asset.files', return_value=Path(d)):
            path = Path(d)/'gui_web'/'index.html'
            path.parent.mkdir()
            with self.assertRaises(ScopeError):
                read_web_html()
            path.write_bytes(b'x'*(MAX_HTML_BYTES+1))
            with self.assertRaises(ScopeError):
                read_web_html()

    def test_startup_cancel(self):
        with patch.object(host,'read_web_html',return_value='<html></html>'), patch.object(host,'preflight',return_value='chromium'), patch.object(host,'choose_output',return_value=None), patch.object(host,'Session') as session:
            self.assertEqual(host.main([]),0)
            session.assert_not_called()

    def test_help_reports_build_profile_without_starting_runtime(self):
        from contextlib import redirect_stdout
        from io import StringIO
        for packages in (('STANDARD',), ('DELUXE',), ('STANDARD','DELUXE','PREMIUM')):
            with self.subTest(packages=packages), patch.object(host,'allowed_packages',return_value=packages), patch.object(host,'preflight') as preflight, redirect_stdout(StringIO()) as stdout:
                with self.assertRaises(SystemExit) as exited:
                    host.main(['--help'])
                self.assertEqual(exited.exception.code,0)
                self.assertIn('{' + ','.join(packages) + '}',stdout.getvalue())
                preflight.assert_not_called()

    def test_zipimport_asset(self):
        root = Path(__file__).resolve().parents[1]/'src'/'ax_web_inspector'
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d)/'app.zip'
            with zipfile.ZipFile(archive,'x') as z:
                z.writestr('ax_web_inspector/__init__.py','')
                z.writestr('ax_web_inspector/scope.py','class ScopeError(ValueError): pass\n')
                z.write(root/'gui_web_asset.py','ax_web_inspector/gui_web_asset.py')
                z.write(root/'gui_web'/'index.html','ax_web_inspector/gui_web/index.html')
                z.writestr('ax_web_inspector/gui_web/',b'')
            code = 'import sys,hashlib; sys.path.insert(0,sys.argv[1]); from ax_web_inspector.gui_web_asset import read_web_html; print(hashlib.sha256(read_web_html().encode()).hexdigest())'
            result = subprocess.run([sys.executable,'-I','-c',code,str(archive)],capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)
            import hashlib
            self.assertEqual(result.stdout.strip(),hashlib.sha256((root/'gui_web'/'index.html').read_bytes()).hexdigest())
