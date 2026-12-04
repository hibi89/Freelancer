import unittest
from types import SimpleNamespace
from ax_web_inspector.link_evidence import capture_links, clean_links, link_html, link_detail


class LinkEvidenceTests(unittest.TestCase):
    def test_two_distinct_broken_targets(self):
        plan = SimpleNamespace(pages=['private-source', 'private-target1', 'private-target2'])
        responses = {url: SimpleNamespace(status=404) for url in plan.pages[1:]}
        rows = capture_links([(0, 1), (0, 2), (0, 2)], plan, responses)
        rows = clean_links(rows, 3, {'pages': [{'page': i, 'status': responses[url].status if url in responses else None} for i, url in enumerate(plan.pages)]})
        self.assertEqual(len(rows), 2)
        self.assertIn('대상 1 / HTTP 404', link_detail(rows, 0, 'FAIL'))
        self.assertIn('대상 2 / HTTP 404', link_detail(rows, 0, 'FAIL'))
        self.assertNotIn('private-', link_html(rows))

    def test_unmeasured_and_warning(self):
        rows = clean_links([{'source': 0, 'target': 1, 'status': None}, {'source': 0, 'target': 2, 'status': 503}], 3)
        self.assertIn('미측정', link_detail(rows, 0, 'NOT_RUN'))
        self.assertIn('503', link_detail(rows, 0, 'WARN'))
        self.assertEqual(link_detail(rows, 0, 'FAIL'), '')

    def test_invalid_or_conflicting_rows(self):
        row = {'source': 0, 'target': 1, 'status': 404}
        for bad in ([row, row], [dict(row, target=2)], [dict(row, status=True)], [dict(row, url='secret')]):
            with self.assertRaises(ValueError):
                clean_links(bad, 2)
        with self.assertRaisesRegex(ValueError, 'CONFLICT'):
            clean_links([row], 2, {'pages': [{'page': 1, 'status': 200}]})

    def test_empty(self):
        self.assertEqual(clean_links([], 1), [])
        self.assertIn('관측된 승인 링크 없음', link_html([]))
