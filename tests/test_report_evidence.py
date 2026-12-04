import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ax_web_inspector.scope import ScanPlan, Response, ScopeError
from ax_web_inspector.static_scan import inspect_http
from ax_web_inspector.report import validate_result, render_html, export_report


class EvidenceTests(unittest.TestCase):
    def scan(self):
        plan=ScanPlan('https://example.com/private-page',True,True,('https://example.com/about',))
        with patch('ax_web_inspector.static_scan.ScopedTransport.fetch',side_effect=[Response(200,b'<title>private-content</title>',None,'text/html',plan.pages[1]),ScopeError('ROBOTS_DENIED')]):
            result=inspect_http('PREMIUM',plan)
        return plan,result

    def test_provenance_redacted_and_ordered(self):
        p,r=self.scan();ev=validate_result(r)['http_evidence'];rows=ev['pages']
        self.assertEqual(rows[0]['url_sha256'],hashlib.sha256(p.start.encode()).hexdigest())
        self.assertEqual(rows[0]['status'],200);self.assertEqual(rows[0]['final_page'],1)
        self.assertIsNone(rows[1]['status']);self.assertIsNone(rows[1]['observed_at'])
        markup=render_html(r);self.assertIn('HTTP 실행 근거',markup)
        self.assertIn(ev['run_id'],markup)
        for forbidden in ('example.com','private-page','private-content'):
            self.assertNotIn(forbidden,markup);self.assertNotIn(forbidden,repr(ev))

    def test_forged_evidence_rejected(self):
        _,r=self.scan();r['http_evidence']['pages'][0]['status']=None
        with self.assertRaises(ScopeError):validate_result(r)
        _,r=self.scan();r['http_evidence']['pages'][0]['url_sha256']='<script>'
        with self.assertRaises(ScopeError):validate_result(r)
        _,r=self.scan();r['http_evidence']['pages'][0]['observed_at']='2000-01-01T00:00:00+00:00'
        with self.assertRaises(ScopeError):validate_result(r)

    def test_failed_export_has_no_published_report(self):
        _,r=self.scan()
        def fail(markup,path,exe):
            path.write_bytes(b'partial');raise RuntimeError('fixture')
        with tempfile.TemporaryDirectory() as d,patch('ax_web_inspector.report._pdf',side_effect=fail):
            old=Path(d)/'report.pdf';old.write_bytes(b'preserve')
            run,m=export_report(r,d)
            self.assertEqual(m['status'],'REPORT_EXPORT_FAILED')
            self.assertEqual({p.name for p in run.iterdir()},{'manifest.json'})
            self.assertEqual(old.read_bytes(),b'preserve')
