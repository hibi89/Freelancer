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
from scripts.build_dev import source_archive, windows_build, runtime_inventory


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
                self.assertFalse(any(n.endswith('.pyc') for n in z.namelist()))
            m=json.loads((p.parent/'manifest.json').read_text())
            self.assertEqual(m['sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
            self.assertFalse(m['release_approved'])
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

    def test_inventory_not_release(self):
        self.assertFalse(runtime_inventory()['release_approved'])
