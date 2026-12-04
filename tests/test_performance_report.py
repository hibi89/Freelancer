import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ax_web_inspector.scope import ScanPlan, Response, ScopeError
from ax_web_inspector.static_scan import inspect_http
from ax_web_inspector.report import render_html, validate_result, export_report


class PerformanceReportTests(unittest.TestCase):
    def test_integrated_import_and_report(self):
        plan=ScanPlan('https://example.com/',True,True)
        data={'lighthouseVersion':'12.8.2','fetchTime':'2026-12-04T00:00:00Z','requestedUrl':plan.start,'finalDisplayedUrl':plan.start,'configSettings':{'formFactor':'mobile','throttlingMethod':'simulate'},'audits':{'largest-contentful-paint':{'numericValue':2300,'numericUnit':'ms','scoreDisplayMode':'numeric'},'image-alt':{'score':0,'scoreDisplayMode':'binary','details':{'private':'hidden'}}}}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'lhr.json';p.write_text(json.dumps(data))
            with patch('ax_web_inspector.static_scan.ScopedTransport.fetch',return_value=Response(200,b'<title>Fixture</title>',None,'text/html')):
                r=inspect_http('PREMIUM',plan,lighthouse_path=p)
            lr=r['imported_lighthouse'];lr['score']=100;lr['live_runner_verified']=True;lr['metrics'][0]['raw']='secret'
            clean=validate_result(r);self.assertIsNone(clean['score']);self.assertFalse(clean['imported_lighthouse']['live_runner_verified'])
            self.assertNotIn('secret',repr(clean));self.assertNotIn('hidden',repr(clean))
            markup=render_html(r);self.assertIn('출처 미검증',markup);self.assertIn('2300',markup)
            self.assertNotIn('example.com',markup)
            import os,shutil
            exe=os.environ.get('AX_CHROMIUM') or shutil.which('chromium')
            if exe:
                folder,manifest=export_report(r,d,executable_path=exe)
                self.assertEqual(manifest['status'],'PARTIAL_HTTP_REPORT_SAVED')
                self.assertTrue((folder/'report.pdf').read_bytes().startswith(b'%PDF-'))
            lr['metrics'][0]['value']=float('nan')
            with self.assertRaises(ScopeError): validate_result(r)

    def test_denial_before_network(self):
        plan=ScanPlan('https://example.com/',True,True)
        with patch('ax_web_inspector.static_scan.ScopedTransport') as transport:
            with self.assertRaisesRegex(ScopeError,'LIGHTHOUSE_PACKAGE_DENIED'):
                inspect_http('STANDARD',plan,lighthouse_path='missing.json')
            with self.assertRaisesRegex(ScopeError,'LIGHTHOUSE_FILE_UNREADABLE'):
                inspect_http('DELUXE',plan,lighthouse_path='missing.json')
            transport.assert_not_called()
