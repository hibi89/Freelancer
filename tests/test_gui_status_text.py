import unittest
from ax_web_inspector.gui_actions import status_text, SAVED

class StatusTextTests(unittest.TestCase):
    def test_saved_requires_verified_folder(self):
        for status in SAVED:
            self.assertIn('저장 완료', status_text(status, True))
            self.assertIn('확인 실패', status_text(status, False))

    def test_cancel(self):
        self.assertIn('미저장', status_text('CANCELLED'))
        self.assertIn('자동 열기 제한', status_text('CANCELLED_AFTER_EXPORT'))

    def test_failure(self):
        self.assertIn('DNS_FAILED', status_text('DNS_FAILED'))
        self.assertNotIn('secret', status_text('secret'))
