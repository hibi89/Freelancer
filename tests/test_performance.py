import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
from ax_web_inspector.scope import ScanPlan, ScopeError
from ax_web_inspector.checks.performance import parse_lighthouse, load_lighthouse, main


class PerformanceTests(unittest.TestCase):
    def setUp(self):
        self.plan = ScanPlan('https://example.com/', True, True)
        self.report = {'lighthouseVersion': '12.8.2', 'fetchTime': '2026-12-04T00:00:00Z',
                       'requestedUrl': self.plan.start, 'finalDisplayedUrl': self.plan.start,
                       'configSettings': {'formFactor': 'mobile', 'throttlingMethod': 'simulate'},
                       'audits': {'largest-contentful-paint': {'numericValue': 2300, 'numericUnit': 'ms', 'scoreDisplayMode': 'numeric', 'details': {'secret': 'hidden-value'}},
                                  'cumulative-layout-shift': {'numericValue': 0.12, 'numericUnit': 'unitless', 'scoreDisplayMode': 'numeric'},
                                  'image-alt': {'score': 0, 'scoreDisplayMode': 'binary'},
                                  'label': {'score': 1, 'scoreDisplayMode': 'binary'}}}

    def raw(self):
        return json.dumps(self.report).encode()

    def test_import_redacted_metrics(self):
        r = parse_lighthouse(self.raw(), self.plan)
        self.assertEqual(r['metrics'][0]['value'], 2300)
        self.assertEqual(r['metrics'][-1]['value'], .12)
        self.assertEqual(r['metrics'][1]['status'], 'NOT_RUN')
        self.assertEqual(r['accessibility'][0]['status'], 'IMPORTED_FAIL')
        self.assertEqual(r['accessibility'][1]['status'], 'IMPORTED_PASS')
        self.assertNotIn('hidden-value', repr(r))
        self.assertNotIn('example.com', repr(r))
        self.assertFalse(r['live_runner_verified'])
        self.assertIsNone(r['score'])

    def test_target_and_error_rejected(self):
        self.report['finalDisplayedUrl'] = 'https://other.example/'
        with self.assertRaises(ScopeError): parse_lighthouse(self.raw(), self.plan)
        self.report['finalDisplayedUrl'] = self.plan.start
        self.report['runtimeError'] = {'code': 'FAILED'}
        with self.assertRaises(ScopeError): parse_lighthouse(self.raw(), self.plan)

    def test_invalid_numeric_not_measured(self):
        for val in (True, -1, float('nan'), float('inf'), 10**400):
            self.report['audits']['largest-contentful-paint']['numericValue'] = val
            self.assertIsNone(parse_lighthouse(self.raw(), self.plan)['metrics'][0]['value'])
        self.report['audits']['largest-contentful-paint']['numericValue'] = 1000
        self.report['audits']['largest-contentful-paint']['numericUnit'] = 'bytes'
        self.assertIsNone(parse_lighthouse(self.raw(), self.plan)['metrics'][0]['value'])

    def test_file_bound_and_profile(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'report.json'; path.write_bytes(self.raw())
            self.assertFalse(load_lighthouse(path, self.plan)['sale_approved'])
            output = StringIO()
            with patch('ax_web_inspector.orchestrator_profile.PROFILE','STANDARD'), patch('ax_web_inspector.checks.performance.load_lighthouse') as load, redirect_stdout(output):
                self.assertEqual(main(['--input',str(path),'--url',self.plan.start,'--package','DELUXE','--authorized','--terms-checked']),2)
                load.assert_not_called()
            self.assertEqual(json.loads(output.getvalue()), {'status':'IMPORT_REJECTED','sale_approved':False})
            path.write_bytes(b'x' * (8*1024*1024 + 1))
            with self.assertRaises(ScopeError): load_lighthouse(path, self.plan)
        with self.assertRaises(ScopeError): parse_lighthouse(b'{"a":1,"a":2}', self.plan)

    def test_real_cli_no_network(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'report.json'; path.write_bytes(self.raw())
            r = subprocess.run([sys.executable,'-m','ax_web_inspector.checks.performance','--input',str(path),'--url',self.plan.start,'--package','DELUXE','--authorized','--terms-checked'],capture_output=True,text=True,timeout=10,env=os.environ.copy())
            self.assertEqual(r.returncode,0,r.stderr+r.stdout)
            self.assertEqual(json.loads(r.stdout)['source'],'LOCAL_LIGHTHOUSE_JSON_UNVERIFIED')
