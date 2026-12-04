import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from ax_web_inspector.scope import ScanPlan, ScopeError
from ax_web_inspector.static_scan import inspect_http
from ax_web_inspector.orchestrator import summarize
from ax_web_inspector.orchestrator_profile import allowed_packages
from ax_web_inspector.report import render_html
from scripts.build_dev import source_archive


class ProfileTests(unittest.TestCase):
    def test_static_network_denial_before_transport(self):
        p=ScanPlan('https://example.com/',True,True)
        with patch('ax_web_inspector.orchestrator_profile.PROFILE','STANDARD'), patch('ax_web_inspector.static_scan.ScopedTransport') as transport:
            with self.assertRaisesRegex(ScopeError,'PACKAGE_NOT_IN_BUILD_PROFILE'):
                inspect_http('DELUXE',p)
            transport.assert_not_called()

    def test_report_profile_denial(self):
        p=ScanPlan('https://fixture.test/',True,True)
        r=summarize('DELUXE',p,{},[])
        with patch('ax_web_inspector.orchestrator_profile.PROFILE','STANDARD'):
            with self.assertRaisesRegex(ScopeError,'PACKAGE_NOT_IN_BUILD_PROFILE'):
                render_html(r)
        with patch('ax_web_inspector.orchestrator_profile.PROFILE','INVALID'):
            with self.assertRaisesRegex(ScopeError,'BUILD_PROFILE_INVALID'):
                allowed_packages()

    def test_all_profile_artifacts(self):
        for profile, denied in [('STANDARD','DELUXE'),('DELUXE','PREMIUM'),('PREMIUM',None)]:
            with self.subTest(profile=profile), tempfile.TemporaryDirectory() as d:
                p=source_archive(d,profile)
                manifest=json.loads((p.parent/'manifest.json').read_text())
                self.assertEqual(manifest['profile'],profile)
                self.assertFalse(manifest['purchase_verified'])
                command=[sys.executable,str(p),'--help']
                r=subprocess.run(command,capture_output=True,text=True,timeout=15,cwd=d)
                self.assertEqual(r.returncode,0,r.stderr)
                expected='{STANDARD,DELUXE,PREMIUM}' if profile=='PREMIUM' else '{'+profile+'}'
                self.assertIn(expected,r.stdout)
                if denied:
                    r=subprocess.run([sys.executable,str(p),'--self-test','--package',denied,'--output',d],capture_output=True,text=True,timeout=15,cwd=d)
                    self.assertEqual(r.returncode,2)
                    self.assertEqual(list(Path(d).glob('axwi-*')),list(p.parent.parent.glob('axwi-dev-source')))

    def test_invalid_profile_no_output(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'BUILD_PROFILE_INVALID'):source_archive(d,'INVALID')
            self.assertEqual(list(Path(d).iterdir()),[])

    def test_packaged_missing_profile_denied(self):
        with tempfile.TemporaryDirectory() as d:
            source=source_archive(d,'STANDARD')
            broken=Path(d)/'broken.pyz'
            with zipfile.ZipFile(source) as src, zipfile.ZipFile(broken,'x') as dst:
                for info in src.infolist():
                    if info.filename!='ax_web_inspector/build_profile.py':
                        dst.writestr(info,src.read(info.filename))
            r=subprocess.run([sys.executable,str(broken),'--help'],capture_output=True,text=True,timeout=15,cwd=d)
            self.assertNotEqual(r.returncode,0)
            self.assertIn('BUILD_PROFILE_MISSING',r.stderr)
