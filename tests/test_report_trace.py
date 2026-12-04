import unittest
from ax_web_inspector.report_trace import check_trace


def finding(req='R04', rule='http_status', page=0, outcome='PASS', viewport=''):
    return dict(req=req, rule=rule, page=page, outcome=outcome, severity='INFO', count=0, viewport=viewport)


class TraceTests(unittest.TestCase):
    def test_direct_evidence_and_missing_time(self):
        stamp = '2026-12-04T04:00:00+00:00'
        result = {'findings': [finding(), finding('R05', 'console_error', viewport='1280x720'),
                               finding('R04', 'http_status', outcome='NOT_RUN'), finding(page=1)],
                  'http_evidence': {'pages': [{'page': 0, 'status': 200, 'observed_at': stamp},
                                              {'page': 1, 'status': None, 'observed_at': None}]},
                  'scan_context': {'rule_version': 'AXWI_RULES_V1'}}
        trace = check_trace(result)
        self.assertEqual(trace[0]['evidence_ids'], ['http.page.0'])
        self.assertEqual(trace[0]['observed_at'], stamp)
        self.assertEqual(trace[0]['rule_version'], 'AXWI_RULES_V1')
        for row in trace[1:]:
            self.assertEqual(row['evidence_ids'], [])
            self.assertIsNone(row['observed_at'])

    def test_measured_lab_only(self):
        stamp = '2026-12-04T04:01:00+00:00'
        result = {'findings': [finding('R09', 'lighthouse_lab'), finding('R08', 'lighthouse_image_alt'),
                               finding('R08', 'lighthouse_unknown'), finding('R09', 'lighthouse_lab', page=1)],
                  'lighthouse_runs': [{'page': 0, 'status': 'MEASURED', 'evidence': {'observed_at': stamp,
                                      'accessibility': [{'id': 'image-alt'}]}},
                                     {'page': 1, 'status': 'NOT_RUN', 'evidence': None}],
                  'imported_lighthouse': {'observed_at': 'UNVERIFIED'}}
        trace = check_trace(result)
        for row in trace[:2]:
            self.assertEqual(row['evidence_ids'], ['lighthouse.page.0'])
            self.assertEqual(row['observed_at'], stamp)
        for row in trace[2:]:
            self.assertIsNone(row['observed_at'])
            self.assertEqual(row['evidence_ids'], [])

    def test_determinism_duplicates_and_tampering(self):
        row = finding()
        result = {'findings': [row, dict(row)], 'check_trace': [{'check_id': '<script>'}]}
        traces = check_trace(result)
        self.assertEqual(traces, check_trace(result))
        self.assertNotEqual(traces[0]['check_id'], traces[1]['check_id'])
        self.assertEqual(traces[0]['row_sha256'], traces[1]['row_sha256'])
        self.assertNotIn('<script>', str(traces))
        self.assertIsNone(traces[0]['rule_version'])
        result['findings'][0]['outcome'] = 'WARN'
        self.assertNotEqual(traces[0]['row_sha256'], check_trace(result)[0]['row_sha256'])
