import unittest
from ax_web_inspector.report_contract import clean_edges, score_slots_html, report_manifest


class ReportContractTests(unittest.TestCase):
    def test_package_graph_and_invalid_edges(self):
        self.assertEqual(clean_edges([(0, 1)], 2, 'DELUXE'), [[0, 1]])
        self.assertEqual(clean_edges([], 2, 'STANDARD'), [])
        for value, package in (([(0, 1)], 'STANDARD'), ([(0, 1), (0, 1)], 'PREMIUM'), ([(0, True)], 'DELUXE'), ([(1, 2)], 'PREMIUM'), ('bad', 'DELUXE')):
            with self.assertRaises(ValueError):
                clean_edges(value, 2, package)

    def test_score_missing_slots_and_escape(self):
        slot = dict(req='R06', page=1, viewport='', rule='<script>', reason='MISSING')
        html = score_slots_html({'slots': [slot, dict(slot, reason='OBSERVED')]})
        self.assertIn('미산정 1건', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertNotIn('<script>', html)
        self.assertIn('미산정 슬롯 없음', score_slots_html({}))

    def test_manifest_safe_provenance_and_failure(self):
        result = dict(schema_version=1, package='PREMIUM', mode='SCOPED_BROWSER_PARTIAL',
                      http_evidence={'run_id': 'a'*32, 'raw_url': 'secret'}, scan_context={'rule_version':'AXWI_RULES_V1'})
        manifest = report_manifest(result, 'REPORT_EXPORT_FAILED', {})
        self.assertEqual(manifest['manifest_version'], 1)
        self.assertEqual(manifest['run_id'], 'a'*32)
        self.assertFalse(manifest['sale_approved'])
        self.assertNotIn('secret', str(manifest))
        self.assertEqual(manifest['files'], {})
