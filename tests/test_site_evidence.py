import unittest
from ax_web_inspector.site_evidence import capture_seo, clean_seo, seo_html, observed_paths, paths_html


class SiteEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.rows = capture_seo(0, '', dict(title=1, description=0, h1=3, canonical=0, robots=2, private='secret'))
        self.findings = [dict(req='R06', page=0, viewport='', rule=r['rule'], outcome='PASS' if r['rule']=='missing_title' else 'WARN', count=int(r['rule']!='missing_title')) for r in self.rows]

    def test_preserve_counts_without_text(self):
        clean = clean_seo(self.rows, 1, self.findings)
        self.assertEqual(len(clean), 5)
        html = seo_html(clean)
        self.assertIn('H1 개수: 3', html)
        self.assertIn('robots 선언 개수: 2', html)
        self.assertNotIn('secret', html)

    def test_reject_conflicts(self):
        for bad in ([dict(self.rows[0], value=0)], [dict(self.rows[0], value=True)], self.rows + self.rows, [dict(self.rows[0], viewport='390x844')], [dict(self.rows[0], secret='x')]):
            with self.assertRaises(ValueError):
                clean_seo(bad, 1, self.findings)

    def test_rendered_separate(self):
        rows = capture_seo(0, '390x844', dict(h1=2))
        findings = [dict(req='R06', page=0, viewport='390x844', rule='rendered_h1_count_not_one', outcome='WARN', count=1)]
        self.assertEqual(clean_seo(rows, 1, findings), rows)
        self.assertIn('390x844', seo_html(rows))

    def test_paths_cycle_and_unobserved(self):
        rows = observed_paths([(0, 2), (2, 1), (1, 0), (2, 2), (0, 2)], 4)
        self.assertEqual(rows[1]['path'], [0, 2, 1])
        self.assertEqual(rows[2]['incoming'], [0])
        self.assertIsNone(rows[3]['path'])
        self.assertIn('미확정', paths_html([], 2))

    def test_shortest_deterministic(self):
        rows = observed_paths([(0, 2), (0, 1), (2, 3), (1, 3)], 4)
        self.assertEqual(rows[3]['path'], [0, 1, 3])

    def test_conflicting_findings_denied(self):
        with self.assertRaises(ValueError):
            clean_seo(self.rows, 1, self.findings + [dict(self.findings[0], outcome='WARN', count=1)])

    def test_trace_uses_evidence_id_without_timestamp(self):
        from ax_web_inspector.report_trace import check_trace
        rows = clean_seo(self.rows, 1, self.findings)
        traces = check_trace({'findings': self.findings, 'seo_evidence': rows})
        html = seo_html(rows)
        self.assertTrue(all(len(t['evidence_ids']) == 1 and t['observed_at'] is None for t in traces))
        self.assertTrue(all(t['evidence_ids'][0] in html for t in traces))
