import unittest
from ax_web_inspector.checks.performance_status import complete_lab_runs, metric_coverage
from ax_web_inspector.score_policy import LAB_TARGETS


def run(page=0):
    return dict(page=page, status='MEASURED', blocked_requests=0, network_errors=0, http_errors=0,
                evidence=dict(source='SCOPED_CHROMIUM_LAB', metrics=[
                    dict(id=k, unit=u, value=v, status='MEASURED') for k, (u,v) in LAB_TARGETS.items()]))


class CoverageTests(unittest.TestCase):
    def test_complete(self):
        self.assertTrue(complete_lab_runs([run(), run(1)], 2))
        self.assertEqual(len(metric_coverage(run())), 5)

    def test_partial_and_empty_never_pass(self):
        r = run()
        r['evidence']['metrics'].pop()
        self.assertEqual(len(metric_coverage(r)), 4)
        self.assertFalse(complete_lab_runs([r], 1))
        self.assertFalse(complete_lab_runs([], 1))
        self.assertFalse(complete_lab_runs([run(), run()], 2))

    def test_route_failures(self):
        for key in ('blocked_requests', 'network_errors', 'http_errors'):
            self.assertFalse(complete_lab_runs([dict(run(), **{key:1})], 1))

    def test_invalid_duplicate_import(self):
        for value in (True, -1, float('nan'), float('inf')):
            r = run()
            r['evidence']['metrics'][0]['value'] = value
            self.assertFalse(complete_lab_runs([r], 1))
        r = run()
        r['evidence']['metrics'].append(r['evidence']['metrics'][0])
        self.assertFalse(complete_lab_runs([r], 1))
        r = run()
        r['evidence']['source'] = 'LOCAL_LIGHTHOUSE_JSON_UNVERIFIED'
        self.assertFalse(complete_lab_runs([r], 1))

    def test_missing_run_evidence(self):
        self.assertEqual(metric_coverage(dict(status='ERROR', evidence=None)), ())
        self.assertFalse(complete_lab_runs([dict(page=0,status='ERROR',evidence=None)], 1))

    def test_safe_unavailable_reason(self):
        from ax_web_inspector.checks.performance_status import unavailable_reason
        self.assertEqual(unavailable_reason({}), 'LIGHTHOUSE_METRICS_UNAVAILABLE_MISSING')
        for fields, suffix in (({'errorMessage':'private URL'}, 'AUDIT_ERROR'),
                               ({'scoreDisplayMode':'error'}, 'FORMAT'),
                               ({'scoreDisplayMode':'numeric'}, 'VALUE')):
            audits = {key:dict(numericUnit=unit, **fields) for key,(unit,_) in LAB_TARGETS.items()}
            self.assertEqual(unavailable_reason(audits), 'LIGHTHOUSE_METRICS_UNAVAILABLE_'+suffix)
        self.assertEqual(unavailable_reason({'largest-contentful-paint':{'errorMessage':'private URL'}}),
                         'LIGHTHOUSE_METRICS_UNAVAILABLE')
