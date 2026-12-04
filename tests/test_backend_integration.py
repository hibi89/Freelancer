"""Package-to-report contract using in-memory observations, not a live scan."""
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ax_web_inspector.checks.performance import ACCESSIBILITY, METRICS, _parse
from ax_web_inspector.orchestrator import PACKAGES, summarize
from ax_web_inspector.report import export_report, render_html, validate_result
from ax_web_inspector.scope import Response, ScanPlan, ScopeError


class BackendIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.plan = ScanPlan('https://fixture.test/', True, True, ('https://fixture.test/next',))
        self.responses = {self.plan.start: Response(200, b'<title>PRIVATE_TITLE</title><h1>one</h1><a href="/next">next</a>', None, 'text/html'),
                          self.plan.pages[1]: Response(404, b'PRIVATE_BODY', None, 'text/html')}
        self.observations = [SimpleNamespace(page_index=0, viewport=vp, status=200, page_errors=1,
                             console_errors=0, failed_requests=0, blocked_requests=1, http_errors=(),
                             dom={'broken_images': 0, 'horizontal_overflow_px': 40, 'missing_alt': 1,
                                  'rendered_seo': dict(title=1, description=0, h1=1, canonical=0, robots=0,
                                                       link_count=1, targets=[1], unmeasured=0)}, outcome='OBSERVED_SCOPED')
                             for vp in ((1280, 720), (390, 844))]
        raw = dict(lighthouseVersion='13.7.0', chromiumVersion='156.0.8078.4', fetchTime='2026-12-04T00:00:00Z',
                   requestedUrl=self.plan.start, finalDisplayedUrl=self.plan.start,
                   configSettings=dict(formFactor='mobile', throttlingMethod='simulate',
                                       screenEmulation=dict(width=390, height=844, deviceScaleFactor=2)),
                   audits={**{k: dict(numericValue=0.1 if u == 'unitless' else 100, numericUnit=u, scoreDisplayMode='numeric') for k, u in METRICS.items()},
                           **{k: dict(score=1, scoreDisplayMode='binary') for k in ACCESSIBILITY}})
        self.runs = [dict(page=0, status='MEASURED', reason=None,
                          evidence=_parse(json.dumps(raw).encode(), self.plan.start, 0, automated=True),
                          blocked_requests=1, network_errors=0, http_errors=0),
                     dict(page=1, status='NOT_RUN', reason='LIGHTHOUSE_PAGE_UNAVAILABLE', evidence=None,
                          blocked_requests=0, network_errors=0, http_errors=0)]

    def result(self, package):
        runs = self.runs if package != 'STANDARD' else None
        result = summarize(package, self.plan, self.responses, self.observations, lighthouse=runs)
        result.update(mode='SYNTHETIC_BROWSER_FIXTURE', coverage=dict(requested=2, received=2, cancelled=False, failures=[]))
        if runs is not None:
            result['lighthouse_runs'] = copy.deepcopy(runs)
        return result

    def test_all_packages_and_idempotent_report(self):
        results = {p: validate_result(self.result(p)) for p in PACKAGES}
        for package, result in results.items():
            with self.subTest(package=package):
                self.assertEqual(result, validate_result(result))
                self.assertEqual(len(result['findings']), len(result['check_trace']))
                self.assertTrue(all(r['req'] in PACKAGES[package] for r in result['findings']))
                markup = render_html(result)
                for private in ('PRIVATE_TITLE', 'PRIVATE_BODY', 'fixture.test'):
                    self.assertNotIn(private, markup)
                    self.assertNotIn(private, json.dumps(result))
                self.assertIsNone(result['score'])
        standard, deluxe, premium = (results[p] for p in ('STANDARD', 'DELUXE', 'PREMIUM'))
        self.assertEqual(standard['edges'], [])
        self.assertNotIn('seo_evidence', standard)
        self.assertNotIn('link_evidence', deluxe)
        self.assertNotIn('score_readiness', deluxe)
        self.assertEqual(premium['link_evidence'], standard['link_evidence'])
        self.assertEqual(premium['seo_evidence'], deluxe['seo_evidence'])
        self.assertEqual(premium['score_readiness']['status'], 'INCOMPLETE')
        self.assertIsNone(premium['score_readiness']['score'])
        self.assertEqual([r for r in premium['findings'] if r['req'] in PACKAGES['STANDARD']], standard['findings'])
        self.assertEqual([r for r in premium['findings'] if r['req'] in PACKAGES['DELUXE']], deluxe['findings'])

    def test_lab_rows_reconciled_at_actual_report_boundary(self):
        result = self.result('PREMIUM')
        audit = next(r for r in result['findings'] if r['rule'] == 'lighthouse_image_alt')
        audit.update(outcome='PASS')
        clean = validate_result(result)
        row = next(r for r in clean['findings'] if r['rule'] == 'lighthouse_image_alt')
        self.assertEqual(row['outcome'], 'NOT_RUN')
        self.assertIn('자원 제한 있음', render_html(clean))
        self.assertEqual(next(r for r in clean['findings'] if r['rule'] == 'lighthouse_lab' and r['page'] == 0)['outcome'], 'NOT_RUN')

    def test_reject_wrong_package_and_invalid_rule(self):
        r = self.result('STANDARD')
        r['seo_evidence'] = []
        with self.assertRaisesRegex(ScopeError, 'SEO_EVIDENCE_PACKAGE_DENIED'):
            validate_result(r)
        r = self.result('DELUXE')
        r['findings'][0]['rule'] = '<script>private</script>'
        with self.assertRaises(ScopeError):
            validate_result(r)

    def test_atomic_failure_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory, patch('ax_web_inspector.report._pdf', side_effect=RuntimeError('fixture')):
            original = Path(directory) / 'index.html'
            original.write_text('preserve')
            folder, manifest = export_report(self.result('PREMIUM'), directory)
            self.assertEqual(original.read_text(), 'preserve')
            self.assertEqual(manifest['status'], 'REPORT_EXPORT_FAILED')
            self.assertEqual(manifest['files'], {})
            self.assertEqual(set(p.name for p in folder.iterdir()), {'manifest.json'})

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM'), 'explicit local Chromium required')
    def test_actual_export_all_packages(self):
        with tempfile.TemporaryDirectory() as directory:
            for package in PACKAGES:
                with self.subTest(package=package):
                    folder, manifest = export_report(self.result(package), directory, executable_path=os.environ['AX_CHROMIUM'])
                    self.assertEqual(manifest['status'], 'PARTIAL_SYNTHETIC_BROWSER_REPORT_SAVED')
                    self.assertFalse(manifest['sale_approved'])
                    self.assertEqual((folder / 'report.pdf').read_bytes()[:5], b'%PDF-')
                    for filename, digest in manifest['files'].items():
                        self.assertEqual(hashlib.sha256((folder / filename).read_bytes()).hexdigest(), digest)
                    self.assertEqual(validate_result(json.loads((folder / 'result.json').read_text(encoding='utf8'))), validate_result(self.result(package)))

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM'), 'explicit local Chromium required')
    def test_actual_offline_dom_to_report_all_packages(self):
        from ax_web_inspector.browser import FixtureResource
        from ax_web_inspector.orchestrator import inspect_fixture
        plan = ScanPlan('https://fixture.test/', True, True)
        fixture = FixtureResource(b'<html><head><title>fixture</title></head><body><h1>one</h1><div style="width:1000px">large</div><button></button><script>throw new Error("fixture")</script></body></html>')
        for package in PACKAGES:
            with self.subTest(package=package), tempfile.TemporaryDirectory() as directory:
                result = validate_result(inspect_fixture(package, plan, {plan.start: fixture}, executable_path=os.environ['AX_CHROMIUM']))
                self.assertEqual(len(result['findings']), len(result['check_trace']))
                if package in ('STANDARD', 'PREMIUM'):
                    self.assertTrue(any(r['rule'] == 'javascript_exception' and r['outcome'] == 'WARN' for r in result['findings']))
                if package in ('DELUXE', 'PREMIUM'):
                    self.assertTrue(any(r['rule'] == 'horizontal_overflow' and r['outcome'] == 'WARN' for r in result['findings']))
                folder, manifest = export_report(result, directory, executable_path=os.environ['AX_CHROMIUM'])
                self.assertEqual(manifest['status'], 'PARTIAL_SYNTHETIC_REPORT_SAVED')
                self.assertEqual((folder / 'report.pdf').read_bytes()[:5], b'%PDF-')
                self.assertTrue(all(hashlib.sha256((folder / n).read_bytes()).hexdigest() == digest for n, digest in manifest['files'].items()))
