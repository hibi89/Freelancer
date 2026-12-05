import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from scripts.build_dev import source_archive, windows_build, runtime_inventory, web_asset, verify_web_asset, ROOT, WEB_ASSET


class PackagingTests(unittest.TestCase):
    def test_incomplete_bundle_rejected_before_output(self):
        if os.name != 'nt':
            self.skipTest('Windows builder')
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, 'RUNTIME_INPUTS_INCOMPLETE'):
                windows_build(d, chromium_dir=d)
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_frozen_runtime_discovery(self):
        from ax_web_inspector.checks.performance_runner import _runtime
        with tempfile.TemporaryDirectory() as d:
            runtime = Path(d) / 'runtime'
            (runtime / 'node').mkdir(parents=True)
            (runtime / 'node' / 'node.exe').touch()
            package = runtime / 'lighthouse' / 'node_modules' / 'lighthouse'
            package.mkdir(parents=True)
            (package / 'package.json').write_text('{"version":"13.7.0"}')
            with patch.dict(os.environ, {'AX_LIGHTHOUSE_ROOT': ''}), patch.object(sys, 'frozen', True, create=True), patch.object(sys, 'executable', str(Path(d) / 'app.exe')):
                node, root = _runtime()
            self.assertEqual(Path(node), runtime / 'node' / 'node.exe')
            self.assertEqual(root, runtime / 'lighthouse')

    def test_source_archive_actual_launch(self):
        with tempfile.TemporaryDirectory() as d:
            p=source_archive(d)
            with zipfile.ZipFile(p) as z:
                self.assertIn('__main__.py',z.namelist())
                self.assertIn('ax_web_inspector/gui.py',z.namelist())
                self.assertEqual(z.read(WEB_ASSET.as_posix()), (ROOT/'src'/WEB_ASSET).read_bytes())
                self.assertFalse(any(n.endswith('.pyc') for n in z.namelist()))
            m=json.loads((p.parent/'manifest.json').read_text())
            self.assertEqual(m['sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
            self.assertFalse(m['release_approved'])
            self.assertEqual(m['web_ui_asset'], web_asset(ROOT/'src')[1])
            r=subprocess.run([sys.executable,str(p),'--help'],capture_output=True,text=True,timeout=15,cwd=d)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn('--self-test',r.stdout)
            with self.assertRaises(FileExistsError): source_archive(d)
            self.assertEqual(m['sha256'],hashlib.sha256(p.read_bytes()).hexdigest())

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'),'Chromium missing')
    def test_archive_real_inspection(self):
        with tempfile.TemporaryDirectory() as d:
            p=source_archive(d)
            out=Path(d)/'reports';out.mkdir()
            r=subprocess.run([sys.executable,str(p),'--self-test','--package','STANDARD','--output',str(out)],capture_output=True,text=True,timeout=45,cwd=d)
            self.assertEqual(r.returncode,0,r.stderr+r.stdout)
            self.assertEqual(len(list(out.glob('axwi-*/report.pdf'))),1)
            self.assertEqual(json.loads(r.stdout)['status'],'PARTIAL_SYNTHETIC_REPORT_SAVED')

    @unittest.skipIf(os.name=='nt','Windows-only build requires actual approved dependencies')
    def test_wrong_platform_no_artifact(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'WINDOWS_X64_REQUIRED'): windows_build(d)
            self.assertEqual(list(Path(d).iterdir()),[])

    def test_bundle_ui_asset_missing_tampered_and_duplicate(self):
        _, expected = web_asset(ROOT/'src')
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, 'WEB_UI_ASSET_MISMATCH'):
                verify_web_asset(d, expected)
            p = Path(d)/'_internal'/WEB_ASSET
            p.parent.mkdir(parents=True)
            p.write_bytes((ROOT/'src'/WEB_ASSET).read_bytes())
            self.assertEqual(verify_web_asset(d, expected), expected)
            duplicate = Path(d)/WEB_ASSET
            duplicate.parent.mkdir(parents=True)
            duplicate.write_bytes(p.read_bytes())
            with self.assertRaisesRegex(ValueError, 'WEB_UI_ASSET_MISMATCH'):
                verify_web_asset(d, expected)
            duplicate.unlink()
            p.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'WEB_UI_ASSET_MISMATCH'):
                verify_web_asset(d, expected)

    def test_source_archive_checks_only_closed_zip(self):
        original_read = zipfile.ZipFile.read
        reads = []
        def read_closed(archive, *args, **kwargs):
            self.assertEqual(archive.mode, 'r', 'must not read from an open writer')
            reads.append(args[0])
            return original_read(archive, *args, **kwargs)
        with tempfile.TemporaryDirectory() as d, patch.object(zipfile.ZipFile, 'read', read_closed):
            path = source_archive(d)
            self.assertIn(WEB_ASSET.as_posix(), reads)
            with zipfile.ZipFile(path) as archive:
                self.assertIsNone(archive.testzip())
                self.assertTrue(all('\\' not in name for name in archive.namelist()))
                self.assertEqual(archive.read(WEB_ASSET.as_posix()), (ROOT/'src'/WEB_ASSET).read_bytes())

    def test_runtime_lock_cli_forwarding_and_mode_guard(self):
        from scripts.build_dev import main
        from contextlib import redirect_stdout, redirect_stderr
        from io import StringIO
        with patch('scripts.build_dev.windows_build', return_value=Path('candidate.exe')) as build, redirect_stdout(StringIO()):
            self.assertEqual(main(['windows','--output','out','--runtime-lock','expected.json']),0)
            self.assertEqual(build.call_args.kwargs['runtime_lock_path'],'expected.json')
        with patch('scripts.build_dev.source_archive') as archive, redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                main(['source','--output','out','--runtime-lock','expected.json'])
            archive.assert_not_called()

    def test_inventory_not_release(self):
        self.assertFalse(runtime_inventory()['release_approved'])

    def test_lighthouse_copy_creates_parent_exclusively(self):
        from scripts.build_dev import _copy_lighthouse_modules
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root/'source'
            module = source/'node_modules'/'lighthouse'
            module.mkdir(parents=True)
            (module/'package.json').write_bytes(b'fixture')
            runtime = root/'runtime'
            runtime.mkdir()
            _copy_lighthouse_modules(source, runtime)
            self.assertEqual((runtime/'lighthouse'/'node_modules'/'lighthouse'/'package.json').read_bytes(), b'fixture')
            with self.assertRaises(FileExistsError):
                _copy_lighthouse_modules(source, runtime)
            self.assertEqual((module/'package.json').read_bytes(), b'fixture')

    def test_locked_build_rejects_bad_external_input_before_pyinstaller(self):
        from types import SimpleNamespace
        from scripts import build_dev
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            out = root/'out'; out.mkdir()
            chrome = root/'chrome'; chrome.mkdir()
            (chrome/'chrome.exe').write_bytes(b'fixture')
            (chrome/'chrome.dll').write_bytes(b'fixture')
            node = root/'node.exe'; node.write_bytes(b'fixture')
            lighthouse = root/'lighthouse'
            (lighthouse/'node_modules').mkdir(parents=True)
            with patch.object(build_dev, 'os', SimpleNamespace(name='nt')), patch.object(build_dev.platform, 'machine', return_value='AMD64'), patch.object(build_dev, 'runtime_inventory', return_value={'dependencies': {'playwright':'fixture','pyinstaller':'fixture'}}), patch.object(build_dev, 'read_lock', return_value=({}, 'fixture')), patch.object(build_dev, 'verify_external_inputs', side_effect=ValueError('RUNTIME_LOCK_INPUT_MISMATCH')) as verify, patch.object(build_dev.subprocess, 'run') as run:
                with self.assertRaisesRegex(ValueError, 'RUNTIME_LOCK_INPUT_MISMATCH'):
                    windows_build(out, chromium_dir=chrome, node_exe=node, lighthouse_root=lighthouse, runtime_lock_path='expected.json')
                verify.assert_called_once_with({}, chrome.resolve(), node.resolve())
                run.assert_not_called()
            self.assertEqual(list(out.iterdir()), [])

    def test_installed_chrome_rejects_bundled_browser_inputs_and_requires_node(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, 'INSTALLED_CHROME_INPUT_CONFLICT'):
                windows_build(d, chromium_dir=d, installed_chrome=True)
            with self.assertRaisesRegex(ValueError, 'INSTALLED_CHROME_RUNTIME_INPUTS_REQUIRED'):
                windows_build(d, installed_chrome=True)
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_installed_chrome_cli_forwards_build_mode(self):
        from scripts.build_dev import main
        from contextlib import redirect_stdout, redirect_stderr
        from io import StringIO
        with patch('scripts.build_dev.windows_build', return_value=Path('candidate.exe')) as build, redirect_stdout(StringIO()):
            self.assertEqual(main(['windows','--installed-chrome','--output','out','--node-exe','node.exe','--lighthouse-root','lh']), 0)
            self.assertTrue(build.call_args.kwargs['installed_chrome'])
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                main(['source','--installed-chrome','--output','out'])
