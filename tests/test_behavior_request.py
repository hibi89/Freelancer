import unittest
from types import SimpleNamespace
from ax_web_inspector.checks.behavior_request import ResourceEvidence, request_findings


class RequestEvidenceTests(unittest.TestCase):
    def observation(self, evidence):
        return SimpleNamespace(outcome='OBSERVED_SCOPED', page_index=0, viewport=(390, 844),
                               dom={'resource_evidence': evidence.snapshot()})

    def test_redacted_ids_and_distinct_outcomes(self):
        url = 'https://fixture.test/private.png'
        other = 'https://fixture.test/style.css'
        ev = ResourceEvidence((url, other))
        ev.record(url, 'GET', 'http', 404)
        ev.record(url, 'GET', 'http', 404)
        ev.record(other, 'HEAD', 'http', 200)
        ev.record(other, 'GET', 'blocked')
        ev.record(other, 'GET', 'network_error')
        ev.record('https://other.test/?secret=123', 'GET', 'http', 404)
        ev.record(url, 'POST', 'http', 200)
        ev.record(url, 'GET', 'arbitrary private error')
        self.assertNotIn('fixture.test', repr(ev.snapshot()))
        self.assertNotIn('private', repr(ev.snapshot()))
        rows = {f.rule: f for f in request_findings(self.observation(ev))}
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows['approved_resource_0_get_http_404'].outcome, 'FAIL')
        self.assertEqual(rows['approved_resource_0_get_http_404'].count, 2)
        self.assertEqual(rows['approved_resource_1_head_http_200'].outcome, 'PASS')
        self.assertEqual(rows['approved_resource_1_get_blocked'].outcome, 'NOT_RUN')
        self.assertEqual(rows['approved_resource_1_get_network_error'].outcome, 'WARN')

    def test_limit_and_missing(self):
        url = 'https://fixture.test/a'
        ev = ResourceEvidence((url,))
        for _ in range(ev.LIMIT + 7):
            ev.record(url, 'GET', 'http', 200)
        rows = request_findings(self.observation(ev))
        self.assertEqual(rows[0].count, ev.LIMIT)
        self.assertEqual(rows[1].count, 7)
        self.assertEqual(rows[1].outcome, 'NOT_RUN')
        obs = self.observation(ev)
        obs.dom = {}
        self.assertEqual(request_findings(obs)[0].outcome, 'NOT_RUN')
        obs.outcome = 'OBSERVED_FIXTURE'
        self.assertEqual(request_findings(obs), [])
