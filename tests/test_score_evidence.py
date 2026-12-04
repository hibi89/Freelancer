import unittest
from ax_web_inspector.score_evidence import source_conflicts, slot_state
from ax_web_inspector.checks.behavior import http_finding
from dataclasses import asdict


class ScoreEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.pages = [{'page': 0, 'status': 200}, {'page': 1, 'status': 404}]
        self.edges = [[0, 1]]
        self.links = [{'source': 0, 'target': 1, 'status': 404}]
        self.rows = [asdict(http_finding(0, 200)), asdict(http_finding(1, 404))]
        self.rows.append(dict(asdict(http_finding(0, 404)), rule='link_http_missing'))

    def check(self):
        return source_conflicts(self.rows, self.edges, self.pages, self.links)

    def test_consistent_and_duplicate_identical(self):
        self.assertEqual(self.check(), [])
        self.rows.append(dict(self.rows[-1]))
        self.assertEqual(self.check(), [])

    def test_http_conflict(self):
        self.rows[1]['outcome'] = 'PASS'
        self.assertIn('SCORE_HTTP_EVIDENCE_CONFLICT', self.check())

    def test_link_conflicts(self):
        self.rows[-1]['outcome'] = 'PASS'
        self.assertIn('SCORE_LINK_EVIDENCE_CONFLICT', self.check())
        self.rows[-1]['outcome'] = 'FAIL'
        self.links[0]['status'] = 200
        self.assertIn('SCORE_LINK_EVIDENCE_CONFLICT', self.check())
        self.links = None
        self.assertIn('SCORE_LINK_EVIDENCE_MISSING', self.check())

    def test_empty_graph(self):
        self.edges = []
        self.links = []
        self.rows.pop()
        self.assertEqual(self.check(), [])

    def test_slot_states(self):
        self.assertEqual(slot_state(set()), ('NOT_RUN', 'MISSING'))
        self.assertEqual(slot_state({'PASS', 'FAIL'}), ('NOT_RUN', 'CONFLICT'))
        self.assertEqual(slot_state({'ERROR'}), ('NOT_RUN', 'UNMEASURED'))
        self.assertEqual(slot_state({'WARN'}), ('WARN', 'OBSERVED'))
        self.assertEqual(slot_state({'PASS'}), ('PASS', 'OBSERVED'))
