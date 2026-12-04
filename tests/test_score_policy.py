import unittest
from ax_web_inspector.score_policy import evaluate_slots, score_readiness, LAB_TARGETS


def row(req, rule, outcome, page=0, viewport=''):
    return dict(req=req, rule=rule, outcome=outcome, page=page, viewport=viewport)


class ScoreTests(unittest.TestCase):
    def test_weighted_formula_and_duplicates(self):
        rows = [row('A','x','PASS'), row('A','x','PASS'), row('B','y','WARN')]
        result = evaluate_slots(rows, 1, policy={'A':(('x',''),),'B':(('y',''),)}, weights={'A':3,'B':1})
        self.assertEqual(result['score'], 75.0)
        self.assertEqual(result['domains'][0]['measured'], 1)

    def test_missing_conflicting_or_unmeasured_slot(self):
        policy = {'A':(('x|z','both'),)}
        for rows in ([], [row('A','x','PASS',viewport='1280x720')],
                     [row('A','x','PASS',viewport='1280x720'), row('A','z','FAIL',viewport='1280x720'), row('A','x','PASS',viewport='390x844')],
                     [row('A','x','PASS',viewport='1280x720'), row('A','x','NOT_RUN',viewport='390x844')]):
            self.assertIsNone(evaluate_slots(rows,1,policy=policy,weights={'A':1})['score'])

    def test_proposal_never_publishes_score(self):
        result = score_readiness([row('R04','http_status','PASS')], 1)
        self.assertIsNone(result['score'])
        self.assertFalse(result['policy_approved'])
        self.assertEqual(result['weight_denominator'], 7)
        self.assertEqual(next(x for x in result['domains'] if x['req']=='R09')['expected'],5)
        self.assertEqual(next(x for x in result['domains'] if x['req']=='R09')['measured'],0)

    def test_invalid_weights(self):
        with self.assertRaises(ValueError):
            evaluate_slots([],1,policy={'A':()},weights={'A':0})

    def test_lab_thresholds_only_clean_scoped_measurements(self):
        metrics = [dict(id=key, unit=unit, value=maximum, status='MEASURED')
                   for key, (unit, maximum) in LAB_TARGETS.items()]
        metrics[0]['value'] += 1
        run = dict(page=0, status='MEASURED', blocked_requests=0, network_errors=0, http_errors=0,
                   evidence=dict(source='SCOPED_CHROMIUM_LAB', metrics=metrics))
        def domain(runs):
            return next(x for x in score_readiness([],1,lighthouse_runs=runs)['domains'] if x['req']=='R09')
        self.assertEqual((domain([run])['measured'], domain([run])['passed']), (5,4))
        self.assertEqual(domain([dict(run,blocked_requests=1)])['measured'],0)
        self.assertEqual(domain([run,run])['measured'],0)
        self.assertEqual(domain([dict(run,evidence=dict(run['evidence'],source='IMPORTED'))])['measured'],0)
        self.assertIsNone(score_readiness([],1,lighthouse_runs=[run])['score'])
