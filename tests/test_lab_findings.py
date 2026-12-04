import unittest
from dataclasses import asdict
from ax_web_inspector.checks.lab_findings import lab_findings, reconcile_lab_findings
from ax_web_inspector.score_policy import LAB_TARGETS


def measured_run(**changes):
    return dict(page=0, status='MEASURED', reason=None,
                evidence={'source': 'SCOPED_CHROMIUM_LAB',
                          'metrics': [{'id': k, 'unit': u, 'value': v, 'status': 'MEASURED'}
                                      for k, (u, v) in LAB_TARGETS.items()],
                          'accessibility': [{'id': 'image-alt', 'status': 'PASS'},
                                            {'id': 'label', 'status': 'FAIL'}]},
                **{**dict(blocked_requests=0, network_errors=0, http_errors=0), **changes})


class LabFindingsTests(unittest.TestCase):
    def test_complete_and_partial_measurement(self):
        run = measured_run()
        self.assertEqual([r.outcome for r in lab_findings([run])], ['PASS', 'PASS', 'FAIL'])
        run['evidence']['metrics'][0].update(status='NOT_RUN', value=None)
        rows = list(lab_findings([run]))
        self.assertEqual((rows[0].outcome, rows[0].count), ('NOT_RUN', 4))

    def test_resource_limits_do_not_pass_accessibility(self):
        for counter in ('blocked_requests', 'network_errors', 'http_errors'):
            with self.subTest(counter=counter):
                rows = list(lab_findings([measured_run(**{counter: 1})]))
                self.assertEqual([r.outcome for r in rows], ['NOT_RUN', 'NOT_RUN', 'WARN'])

    def test_reconcile_replaces_inconsistent_lab_rows(self):
        original = [asdict(r) for r in lab_findings([measured_run()])]
        static = dict(req='R08', rule='missing_image_alt', page=0, outcome='WARN',
                      severity='MEDIUM', count=1, viewport='390x844')
        rows = reconcile_lab_findings(original + original + [static], [measured_run(blocked_requests=1)])
        self.assertEqual(len(rows), 4)
        self.assertIn(static, rows)
        self.assertNotIn('PASS', {r['outcome'] for r in rows})
        self.assertEqual(rows, reconcile_lab_findings(rows, [measured_run(blocked_requests=1)]))

    def test_unavailable_measurement_does_not_keep_old_audits(self):
        old = [asdict(r) for r in lab_findings([measured_run()])]
        rows = reconcile_lab_findings(old, [{'page': 0, 'status': 'ERROR', 'reason': 'LIGHTHOUSE_TIMEOUT'}])
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]['rule'], rows[0]['outcome']), ('lighthouse_lab', 'ERROR'))
