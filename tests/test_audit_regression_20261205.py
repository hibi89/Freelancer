import unittest
from types import SimpleNamespace
from ax_web_inspector.diagnosis_status import diagnosis_status
from ax_web_inspector.gui_actions import status_text
from ax_web_inspector.checks.structure import is_sitemap_response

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
