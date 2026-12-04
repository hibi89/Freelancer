import unittest
from ax_web_inspector.orchestrator_score import CATALOG, DERIVED, score_result
from ax_web_inspector.score_policy import LAB_TARGETS, VIEWPORTS


def fixture():
    rows = []
    for req, rules in CATALOG.items():
        if req == 'R09':
            continue
        for alternatives, viewport in rules:
            rule = alternatives.split('|')[0]
            if rule in DERIVED:
                continue
            for vp in VIEWPORTS if viewport == 'both' else (viewport,):
                rows.append(dict(req=req, rule=rule, page=0, viewport=vp, outcome='PASS'))
    return dict(package='PREMIUM', page_count=1, mode='SCOPED_BROWSER_PARTIAL', findings=rows, edges=[],
                coverage=dict(requested=1, received=1, cancelled=False, failures=[]),
                http_evidence=dict(pages=[dict(page=0, status=200, observed_at='2026-12-04T03:00:00+00:00')]),
                scan_context=dict(playwright='1.64.0'),
                lighthouse_runs=[dict(page=0, status='MEASURED', blocked_requests=0, network_errors=0, http_errors=0,
                                      evidence=dict(source='SCOPED_CHROMIUM_LAB', metrics=[dict(id=k, unit=u, value=m, status='MEASURED') for k,(u,m) in LAB_TARGETS.items()]))])


class GateTests(unittest.TestCase):
    def test_complete_score_and_equal_weights(self):
        r = fixture()
        s = score_result(r)
        self.assertEqual(s['score'], 100.0)
        self.assertEqual(s['status'], 'MEASURED_CANDIDATE')
        self.assertTrue(s['weights_approved'])
        self.assertFalse(s['sale_approved'])
        self.assertEqual(s['weight_denominator'], 7)
        row = next(x for x in r['findings'] if x['rule'] == 'http_status')
        row['outcome'] = 'WARN'
        self.assertIsNone(score_result(r)['score'])
        self.assertIn('SCORE_HTTP_EVIDENCE_CONFLICT', score_result(r)['reasons'])
        # Arithmetic fixture: align rule and recorded status, not just outcome.
        row['rule'] = 'http_server_error'
        r['http_evidence']['pages'][0]['status'] = 503
        self.assertEqual(score_result(r)['score'], 92.86)

    def test_modes_cancel_missing_measurement_and_evidence(self):
        for mutation in (lambda r:r.update(mode='SYNTHETIC_BROWSER_FIXTURE'),
                         lambda r:r.update(mode='SCOPED_HTTP_PARTIAL'),
                         lambda r:r['coverage'].update(cancelled=True),
                         lambda r:r['coverage'].update(received=0),
                         lambda r:r.pop('http_evidence'),
                         lambda r:r['findings'].pop(),
                         lambda r:r['lighthouse_runs'][0].update(blocked_requests=1)):
            r = fixture()
            mutation(r)
            self.assertIsNone(score_result(r)['score'])

    def test_resource_defects_and_incomplete_scope(self):
        r = fixture()
        r['findings'].append(dict(req='R05', rule='browser_resource_http_404', page=0, viewport=VIEWPORTS[0], outcome='FAIL'))
        self.assertLess(score_result(r)['score'], 100)
        r['findings'].append(dict(req='R05', rule='browser_requests_blocked', page=0, viewport=VIEWPORTS[0], outcome='NOT_RUN'))
        self.assertIsNone(score_result(r)['score'])

    def test_input_cannot_supply_derived_scores(self):
        r = fixture()
        r['score_readiness'] = {'score': 999}
        r['findings'].append(dict(req='R05', rule='score_resource_health', page=0, viewport=VIEWPORTS[0], outcome='FAIL'))
        self.assertEqual(score_result(r)['score'], 100)
        r['edges'] = [(0,0)]
        self.assertIsNone(score_result(r)['score'])
        r['findings'].append(dict(req='R04', rule='link_http_missing', page=0, viewport='', outcome='FAIL'))
        self.assertIsNone(score_result(r)['score'])
        r['link_evidence'] = [dict(source=0, target=0, status=404)]
        self.assertIn('SCORE_LINK_EVIDENCE_CONFLICT', score_result(r)['reasons'])
        self.assertIsNone(score_result(r)['score'])
        # The observed self-link targets the same HTTP 200 page.
        r['link_evidence'][0]['status'] = 200
        r['findings'][-1].update(rule='link_http_status', outcome='PASS')
        self.assertEqual(score_result(r)['score'], 100.0)

    def test_duplicate_conflict_blocks_score(self):
        r = fixture()
        r['findings'].append(dict(r['findings'][0],outcome='FAIL'))
        self.assertIsNone(score_result(r)['score'])
