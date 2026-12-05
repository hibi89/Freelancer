import hashlib
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ax_web_inspector.report import export_report, render_html
from ax_web_inspector.orchestrator import inspect_fixture, summarize
from ax_web_inspector.scope import ScanPlan, ScopeError
from ax_web_inspector.browser import FixtureResource


class ReportTests(unittest.TestCase):
    def result(self):
        return summarize('PREMIUM',ScanPlan('https://fixture.test/',True,True),{},[])

    def test_invalid_row_rejected(self):
        r=self.result()
        r['findings'][0]['rule']='<script>bad</script>'
        with self.assertRaises(ScopeError): render_html(r)

    def test_export_failure_explicit(self):
        with tempfile.TemporaryDirectory() as d, patch('ax_web_inspector.report._pdf',side_effect=RuntimeError('fixture')):
            old=Path(d)/'index.html';old.write_text('keep')
            run,manifest=export_report(self.result(),d)
            self.assertEqual(old.read_text(),'keep')
            self.assertEqual(manifest['status'],'REPORT_EXPORT_FAILED')
            self.assertTrue((run/'manifest.json').is_file())
            self.assertEqual(manifest['manifest_version'],1)
            self.assertEqual(manifest['package'],'PREMIUM')
            self.assertEqual(manifest['result_schema_version'],1)
            self.assertFalse(manifest['sale_approved'])

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'),'Chromium missing')
    def test_actual_pdf_and_html(self):
        plan=ScanPlan('https://fixture.test/',True,True)
        exe=os.environ.get('AX_CHROMIUM') or shutil.which('chromium')
        r=inspect_fixture('PREMIUM',plan,{plan.start:FixtureResource(b'<h1>fixture</h1>')},executable_path=exe)
        with tempfile.TemporaryDirectory() as d:
            run,manifest=export_report(r,d,executable_path=exe)
            self.assertEqual(manifest['status'],'PARTIAL_SYNTHETIC_REPORT_SAVED')
            pdf_bytes = (run/'report.pdf').read_bytes()
            self.assertEqual(pdf_bytes[:5],b'%PDF-')
            self.assertIn(b'/StructTreeRoot', pdf_bytes)
            self.assertIn(b'/Outlines', pdf_bytes)
            self.assertIn('합성 검증 전용',(run/'index.html').read_text(encoding='utf-8'))
            for name,digest in manifest['files'].items():
                self.assertEqual(hashlib.sha256((run/name).read_bytes()).hexdigest(),digest)
            self.assertFalse(manifest['sale_approved'])

    def test_http_partial_coverage_and_redaction(self):
        from ax_web_inspector.static_scan import inspect_http
        from ax_web_inspector.scope import Response
        plan=ScanPlan('https://example.com/',True,True,('https://example.com/next',))
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch',side_effect=[Response(200,b'<title>secret_value</title>',None,'text/html'),ScopeError('ROBOTS_DENIED')]):
            r=inspect_http('PREMIUM',plan)
        markup=render_html(r)
        self.assertIn('HTTP 정적 부분 진단',markup)
        self.assertIn('ROBOTS_DENIED',markup)
        self.assertNotIn('secret_value',markup)
        self.assertNotIn('example.com',markup)
        r['coverage']['failures'][0]['reason']='https://example.com/private'
        with self.assertRaises(ScopeError): render_html(r)

    def test_synthetic_browser_mode_is_explicit_and_has_no_network_provenance(self):
        plan=ScanPlan('https://fixture.test/',True,True)
        result=summarize('STANDARD',plan,{},[])
        result.update(mode='SYNTHETIC_BROWSER_FIXTURE',
                      coverage={'requested':1,'received':1,'cancelled':False,'failures':[]})
        safe=render_html(result)
        self.assertIn('오프라인 합성 Chromium/Lighthouse 검증',safe)
        self.assertIn('합성 응답: 1 / 1',safe)
        self.assertIn('실제 도메인·사이트에 요청하지 않았습니다.',safe)
        result['http_evidence']={'not':'synthetic evidence is never network provenance'}
        with self.assertRaisesRegex(ScopeError,'EVIDENCE_MODE_DENIED'):
            render_html(result)

    def test_synthetic_transport_returns_memory_only_response(self):
        from ax_web_inspector.static_scan import _SyntheticScopedTransport
        plan=ScanPlan('https://fixture.test/',True,True)
        transport=_SyntheticScopedTransport(plan)
        with patch('ax_web_inspector.scope.resolve_public',side_effect=AssertionError('network access forbidden')):
            response=transport.fetch_hop(plan.start)
        self.assertEqual(response.status,200)
        self.assertIn(b'All responses are in memory.',response.body)
        self.assertEqual(transport.budget.requests,2)

    @unittest.skipUnless(os.environ.get('AX_CHROMIUM') or shutil.which('chromium'),'Chromium missing')
    def test_http_partial_real_pdf(self):
        from ax_web_inspector.static_scan import inspect_http
        from ax_web_inspector.scope import Response
        p=ScanPlan('https://example.com/',True,True)
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch',return_value=Response(200,b'<h1>x</h1>',None,'text/html')):
            r=inspect_http('DELUXE',p)
        with tempfile.TemporaryDirectory() as d:
            folder, manifest=export_report(r,d,executable_path=os.environ.get('AX_CHROMIUM') or shutil.which('chromium'))
            self.assertEqual(manifest['status'],'PARTIAL_HTTP_REPORT_SAVED')
            self.assertTrue((folder/'report.pdf').read_bytes().startswith(b'%PDF-'))
            self.assertIn('HTTP 정적 부분 진단',(folder/'index.html').read_text(encoding='utf8'))

    def test_report_score_missing_slots_and_standard_graph_denied(self):
        markup = render_html(self.result())
        self.assertIn('필수 점수 검사 미산정 상세', markup)
        self.assertIn('최종 고객용 점수 정책 미승인', markup)
        self.assertIn('MISSING', markup)
        plan = ScanPlan('https://fixture.test/', True, True)
        r = summarize('STANDARD', plan, {}, [])
        r['edges'] = [[0,0]]
        with self.assertRaisesRegex(ScopeError, 'RESULT_EDGE_PACKAGE_DENIED'):
            render_html(r)

    def test_cancel_before_report_allocation(self):
        with tempfile.TemporaryDirectory() as d, patch('ax_web_inspector.report._pdf') as pdf:
            run, manifest = export_report(self.result(), d, cancelled=lambda: True)
            self.assertIsNone(run)
            self.assertEqual(manifest['status'], 'CANCELLED')
            self.assertEqual(list(Path(d).iterdir()), [])
            pdf.assert_not_called()

    def test_cancel_during_pdf_leaves_only_cancellation_manifest(self):
        state = [False]
        def pdf(markup, path, executable):
            path.write_bytes(b'%PDF-fixture')
            state[0] = True
        with tempfile.TemporaryDirectory() as d, patch('ax_web_inspector.report._pdf', side_effect=pdf):
            old = Path(d)/'index.html'
            old.write_text('keep')
            run, manifest = export_report(self.result(), d, cancelled=lambda: state[0])
            self.assertEqual(manifest['status'], 'CANCELLED')
            self.assertEqual(manifest['files'], {})
            self.assertEqual([p.name for p in run.iterdir()], ['manifest.json'])
            self.assertEqual(json.loads((run/'manifest.json').read_text(encoding='utf-8')), manifest)
            self.assertEqual(old.read_text(), 'keep')

    def test_cancel_during_publish_does_not_expose_partial_success(self):
        state = [False]
        real_replace = os.replace
        def replace(src, dst):
            real_replace(src, dst)
            if Path(src).parent.name == '.staging':
                state[0] = True
        def pdf(markup, path, executable):
            path.write_bytes(b'%PDF-fixture')
        with tempfile.TemporaryDirectory() as d, patch('ax_web_inspector.report._pdf', side_effect=pdf), patch.object(os, 'replace', side_effect=replace):
            run, manifest = export_report(self.result(), d, cancelled=lambda: state[0])
            self.assertEqual(manifest['status'], 'CANCELLED')
            self.assertEqual(manifest['files'], {})
            self.assertEqual([p.name for p in run.iterdir()], ['manifest.json'])
