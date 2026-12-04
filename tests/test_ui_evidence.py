import unittest
from types import SimpleNamespace
from ax_web_inspector.ui_evidence import capture_ui_evidence, clean_ui_evidence, element_detail, ui_evidence_html


class UIEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.rule = 'solid_background_contrast_candidates'
        self.findings = [dict(page=0, viewport='390x844', rule=self.rule, req='R08', outcome='WARN', count=1)]
        self.obs = SimpleNamespace(page_index=0, viewport=(390,844), outcome='OBSERVED_SCOPED', dom={
            'ui_extra': {'low_contrast': 1, 'contrast_details': [{'index': 5, 'ratio': 2.1, 'threshold': 4.5}], 'private_text': 'secret'}})

    def test_capture_clean_render(self):
        rows = capture_ui_evidence([self.obs], self.findings)
        self.assertEqual(rows, clean_ui_evidence(rows, 1, self.findings))
        self.assertIn('5 (대비 2.10:1 / 기준 4.5:1)', element_detail(rows[0]))
        self.assertNotIn('secret', ui_evidence_html(rows))

    def test_no_invented_candidate(self):
        self.assertEqual(capture_ui_evidence([self.obs], []), [])
        self.obs.dom['ui_extra']['contrast_details'][0]['ratio'] = 5
        self.assertEqual(capture_ui_evidence([self.obs], self.findings), [])

    def test_reject_invalid_or_conflicting(self):
        rows = capture_ui_evidence([self.obs], self.findings)
        for bad in (rows + rows, [dict(rows[0], page=1)], [dict(rows[0], elements=[{'index': 0, 'ratio': float('nan'), 'threshold': 4.5}])], [dict(rows[0], elements=[{'index': 0, 'ratio': 1, 'threshold': 3, 'selector': 'secret'}])]):
            with self.assertRaises(ValueError):
                clean_ui_evidence(bad, 1, self.findings)
        with self.assertRaises(ValueError):
            clean_ui_evidence(rows, 1, [])

    def test_control_candidates(self):
        rule = 'clipped_control_candidates'
        findings = [dict(page=0, viewport='390x844', rule=rule, req='R07', outcome='WARN', count=2)]
        self.obs.dom['ui_extra'] = {'clipped_controls': 2, 'clipped_indices': [{'index': 3}, {'index': 8}]}
        rows = capture_ui_evidence([self.obs], findings)
        self.assertEqual(rows, clean_ui_evidence(rows, 1, findings))
        self.assertIn('3, 8', element_detail(rows[0]))

    def test_large_ratio_and_pagination(self):
        rows = capture_ui_evidence([self.obs], self.findings)
        with self.assertRaises(ValueError):
            clean_ui_evidence([dict(rows[0], elements=[{'index': 0, 'ratio': 10**1000, 'threshold': 3}])], 1, self.findings)
        rows[0]['elements'] = [{'index': i, 'ratio': 2, 'threshold': 3} for i in range(200)]
        self.assertEqual(ui_evidence_html(rows).count('<tr>'), 26)

    def test_trace_reference_without_fake_timestamp(self):
        from ax_web_inspector.report_trace import check_trace
        rows = capture_ui_evidence([self.obs], self.findings)
        result = {'findings': [*self.findings, dict(self.findings[0], outcome='NOT_RUN')], 'ui_evidence': rows}
        traces = check_trace(result)
        self.assertIsNone(traces[0]['observed_at'])
        self.assertEqual(len(traces[0]['evidence_ids']), 1)
        self.assertIn(traces[0]['evidence_ids'][0], ui_evidence_html(rows))
        self.assertEqual(traces[1]['evidence_ids'], [])
