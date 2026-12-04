import unittest
from ax_web_inspector.orchestrator_lab_advice import lab_priorities, merge_lab_priorities
from ax_web_inspector.score_policy import LAB_TARGETS


def fixture(count=2):
    runs = [dict(page=p, status='MEASURED', blocked_requests=0, network_errors=0, http_errors=0,
                 evidence=dict(source='SCOPED_CHROMIUM_LAB', metrics=[dict(id=k, unit=u, status='MEASURED', value=v)
                              for k,(u,v) in LAB_TARGETS.items()])) for p in range(count)]
    for run in runs:
        run['evidence']['metrics'][0]['value'] += 100
    return dict(package='PREMIUM', mode='SCOPED_BROWSER_PARTIAL', page_count=count, lighthouse_runs=runs,
                coverage=dict(requested=count, received=count, cancelled=False, failures=[]))


class LabAdviceTests(unittest.TestCase):
    def test_measured_threshold_and_grouped_pages(self):
        rows = lab_priorities(fixture())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['pages'], [0,1])
        self.assertEqual(rows[0]['observations'], [{'page':0,'value':2600},{'page':1,'value':2600}])
        self.assertEqual(rows[0]['target'], 2500)
        self.assertFalse(rows[0]['confirmed_failure'])

    def test_scope_package_cancel_and_failed_page(self):
        for changes in (dict(mode='SYNTHETIC_BROWSER_FIXTURE'), dict(mode='SCOPED_HTTP_PARTIAL'), dict(package='DELUXE')):
            self.assertEqual(lab_priorities(dict(fixture(), **changes)), [])
        r = fixture(); r['coverage']['cancelled'] = True
        self.assertEqual(lab_priorities(r), [])
        r = fixture(); r['coverage']['failures'] = [{'page':1,'reason':'TIMEOUT'}]
        self.assertEqual(lab_priorities(r)[0]['pages'], [0])

    def test_invalid_or_blocked_measurements(self):
        for changes in (dict(status='ERROR'), dict(blocked_requests=1), dict(network_errors=1), dict(http_errors=1)):
            r = fixture(1); r['lighthouse_runs'][0].update(changes)
            self.assertEqual(lab_priorities(r), [])
        r = fixture(1); r['lighthouse_runs'][0]['evidence']['source'] = 'LOCAL_LIGHTHOUSE_JSON_UNVERIFIED'
        self.assertEqual(lab_priorities(r), [])
        r = fixture(1); r['lighthouse_runs'] *= 2
        self.assertEqual(lab_priorities(r), [])
        r = fixture(1); r['lighthouse_runs'][0]['evidence']['metrics'][0]['status'] = 'NOT_RUN'
        self.assertEqual(lab_priorities(r), [])

    def test_merge_deterministic_and_preserves_existing(self):
        existing = dict(req='R04', rule='http_missing', severity='HIGH', pages=[0], confirmed_failure=True)
        plan = dict(priorities=[existing], score_status='INCOMPLETE', unmeasured_rows=2)
        r = fixture()
        merged = merge_lab_priorities(plan,r)
        self.assertEqual(merged['priorities'][0], existing)
        self.assertEqual(len(merged['priorities']),2)
        self.assertEqual(merge_lab_priorities(merged,r),merged)
        self.assertEqual(plan['priorities'],[existing])

    def test_actual_shared_score_boundary_recomputes(self):
        from ax_web_inspector.orchestrator_score import attach_score
        r = fixture()
        r['findings'] = [dict(req='R04', rule='http_missing', page=0, viewport='', outcome='FAIL', severity='HIGH', count=1)]
        r['improvement_plan'] = {'priorities': [{'rule':'fabricated'}]}
        attach_score(r)
        self.assertEqual(r['score_readiness']['status'], 'INCOMPLETE')
        self.assertIsNone(r['score_readiness']['score'])
        self.assertEqual([item['rule'] for item in r['improvement_plan']['priorities']], ['http_missing','lab_target_largest_contentful_paint'])
        attach_score(r)
        self.assertEqual(len(r['improvement_plan']['priorities']),2)
        r['mode'] = 'SYNTHETIC_BROWSER_FIXTURE'
        attach_score(r)
        self.assertEqual([item['rule'] for item in r['improvement_plan']['priorities']],['http_missing'])
