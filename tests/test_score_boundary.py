import unittest
from ax_web_inspector.orchestrator_score import attach_score, CATALOG, DERIVED
from ax_web_inspector.score_policy import LAB_TARGETS, VIEWPORTS, evaluate_slots


def complete_fixture():
    rows = []
    for req, rules in CATALOG.items():
        if req == 'R09':
            continue
        for alternatives, viewport in rules:
            rule = alternatives.split('|')[0]
            if rule in DERIVED:
                continue
            for vp in VIEWPORTS if viewport == 'both' else (viewport,):
                rows.append(dict(req=req, rule=rule, outcome='PASS', page=0, viewport=vp, severity='INFO', count=0))
    return dict(package='PREMIUM', mode='SCOPED_BROWSER_PARTIAL', page_count=1, findings=rows, edges=[], link_evidence=[],
                coverage=dict(requested=1, received=1, cancelled=False, failures=[]),
                http_evidence=dict(pages=[dict(page=0, status=200, observed_at='fixture')]), scan_context=dict(playwright='1.0'),
                lighthouse_runs=[dict(page=0, status='MEASURED', blocked_requests=0, network_errors=0, http_errors=0,
                    evidence=dict(source='SCOPED_CHROMIUM_LAB', metrics=[dict(id=k,unit=u,value=v,status='MEASURED') for k,(u,v) in LAB_TARGETS.items()]))])


class ScoreBoundaryTests(unittest.TestCase):
    def test_complete_candidate_and_source_conflict(self):
        r = complete_fixture()
        attach_score(r)
        self.assertEqual(r['score_readiness']['score'], 100)
        self.assertFalse(r['score_readiness']['policy_approved'])
        self.assertFalse(r['score_readiness']['sale_approved'])
        self.assertEqual(len(r['score_readiness']['slots']), sum(d['expected'] for d in r['score_readiness']['domains']))
        r['http_evidence']['pages'][0]['status'] = 404
        attach_score(r)
        self.assertIsNone(r['score_readiness']['score'])
        self.assertIn('SCORE_HTTP_EVIDENCE_CONFLICT', r['score_readiness']['reasons'])

    def test_missing_slot_and_unmeasured_slot(self):
        r = complete_fixture()
        r['findings'] = [row for row in r['findings'] if row['rule'] != 'missing_image_alt']
        attach_score(r)
        s = r['score_readiness']
        self.assertIsNone(s['score'])
        self.assertEqual([x['reason'] for x in s['slots'] if x['rule']=='missing_image_alt'], ['MISSING','MISSING'])
        self.assertIn('REQUIRED_SCORE_SLOT_UNMEASURED', s['reasons'])

    def test_conflicting_slot_is_not_scored(self):
        r = complete_fixture()
        row = next(x for x in r['findings'] if x['rule']=='console_error')
        r['findings'].append(dict(row, outcome='WARN', severity='MEDIUM'))
        attach_score(r)
        self.assertIsNone(r['score_readiness']['score'])
        self.assertIn('CONFLICT', [x['reason'] for x in r['score_readiness']['slots'] if x['rule']=='console_error'])

    def test_weights_unchanged(self):
        rows = [dict(req='A',rule='x',outcome='PASS',page=0,viewport=''), dict(req='B',rule='y',outcome='WARN',page=0,viewport='')]
        s = evaluate_slots(rows,1,policy={'A':(('x',''),),'B':(('y',''),)},weights={'A':3,'B':1})
        self.assertEqual(s['score'],75.0)
        self.assertEqual([slot['outcome'] for slot in s['slots']],['PASS','WARN'])
