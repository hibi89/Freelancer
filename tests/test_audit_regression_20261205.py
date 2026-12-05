import unittest
import asyncio
from unittest.mock import patch
from types import SimpleNamespace
from ax_web_inspector.diagnosis_status import diagnosis_status
from ax_web_inspector.gui_actions import status_text
from ax_web_inspector.checks.structure import is_sitemap_response
from ax_web_inspector.scope import ScopeError, ScanPlan, Budget
from ax_web_inspector.gui_web_evidence import evidence_rows, finding_detail
from ax_web_inspector.report_trace import check_trace
from ax_web_inspector.browser_live import within_stage

class AuditRegression(unittest.TestCase):
    def test_zero_and_incomplete_diagnosis_not_success(self):
        for received, state in ((0,'FAILED_NO_RESPONSE'), (1,'INCOMPLETE')):
            result={'coverage':{'requested':2,'received':received,'cancelled':False,'failures':[{'page':1,'reason':'BROWSER_START_TIMEOUT'}]}}
            diagnosis=diagnosis_status(result)
            self.assertEqual(diagnosis['state'],state)
            text=status_text('PARTIAL_BROWSER_REPORT_SAVED', True, diagnosis)
            self.assertIn('실패/부분 보고서 파일 저장',text)
            self.assertNotIn('부분 진단 보고서 저장 완료',text)

    def test_sitemap_data_only(self):
        url='https://fixture.test/sitemap.xml'
        response=SimpleNamespace(status=200,location=None,final_url=None,content_type='application/xml; charset=utf-8')
        self.assertTrue(is_sitemap_response(url,response))
        self.assertFalse(is_sitemap_response('https://fixture.test/data.xml',response))
        response.content_type='text/html'
        self.assertFalse(is_sitemap_response(url,response))
        response.content_type='application/xml'
        response.final_url='https://fixture.test/other.xml'
        self.assertFalse(is_sitemap_response(url,response))

    def test_detail_identity_survives_filter_and_does_not_open_path(self):
        row=dict(req='R04',rule='http_status',page=0,outcome='PASS',severity='INFO',count=1,viewport='')
        result={'findings':[dict(row),dict(row,page=1)]}
        result['check_trace']=check_trace(result)
        rows=evidence_rows(result)
        self.assertNotEqual(rows[0]['check_id'],rows[1]['check_id'])
        detail=finding_detail(result,rows[1]['check_id'])
        self.assertEqual(detail['row']['page'],1)
        self.assertIsNone(detail['observed_at'])
        self.assertEqual(detail['details'],[])
        with self.assertRaises(ScopeError):
            finding_detail(result,'../../report.pdf')

    def test_startup_budget_not_request_timeout(self):
        async def run():
            plan=ScanPlan('https://fixture.test/',True,True,request_seconds=1,total_seconds=10)
            transport=SimpleNamespace(plan=plan,budget=Budget(plan),cancelled=lambda:False)
            with patch.object(transport.budget,'remaining',return_value=0.001):
                async def operation():
                    await asyncio.sleep(.02)
                    return 'ready'
                with self.assertRaisesRegex(ScopeError,'BROWSER_TIMEOUT'):
                    await within_stage(operation(),transport,'BROWSER_TIMEOUT')
                self.assertEqual(await within_stage(operation(),transport,'BROWSER_START_TIMEOUT',startup_limit=.1),'ready')
                with self.assertRaisesRegex(ScopeError,'BROWSER_START_TIMEOUT'):
                    await within_stage(operation(),transport,'BROWSER_START_TIMEOUT',startup_limit=.001)
        asyncio.run(run())

    def test_lighthouse_failure_counters_unknown(self):
        from ax_web_inspector.checks.performance_runner import unmeasured
        from ax_web_inspector.checks.performance_report import clean_lab_runs
        from ax_web_inspector.checks.performance_status import complete_lab_runs
        counters = ('blocked_requests', 'network_errors', 'http_errors')
        for status, reason in (('ERROR', 'LIGHTHOUSE_TIMEOUT'), ('NOT_RUN', 'LIGHTHOUSE_RUNTIME_MISSING')):
            row = unmeasured(0, status, reason)
            self.assertTrue(all(row[k] is None for k in counters))
            self.assertEqual(clean_lab_runs([row], 1), [row])
            legacy = dict(row, **{k: 0 for k in counters})
            self.assertEqual(clean_lab_runs([legacy], 1), [row])
            self.assertFalse(complete_lab_runs([row], 1))
            for invalid in (True, -1, '0', 10000001):
                with self.assertRaises(ScopeError):
                    clean_lab_runs([dict(row, blocked_requests=invalid)], 1)
            missing = dict(row)
            del missing['blocked_requests']
            with self.assertRaises(ScopeError):
                clean_lab_runs([missing], 1)
