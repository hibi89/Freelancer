import json
import shutil
import subprocess
import unittest
from ax_web_inspector.checks.performance_diagnostics import NODE_AUDIT_DIAGNOSTICS, audit_failure_suffix


class DiagnosticsTests(unittest.TestCase):
    def test_only_known_unanimous_category(self):
        self.assertEqual(audit_failure_suffix([{'auditFailureKind':'TRACE'}]*5), 'AUDIT_TRACE')
        self.assertEqual(audit_failure_suffix([{'auditFailureKind':'TRACE_NO_NAVSTART'}]*5),
                         'AUDIT_TRACE_NO_NAVSTART')
        self.assertEqual(audit_failure_suffix([{'auditFailureKind':'TRACE_NO_NAVSTART'},
                                               {'auditFailureKind':'TRACE_NO_TRACE'}]), 'AUDIT_TRACE')
        for audits in ([{}], [{'auditFailureKind':'https://private.example'}],
                       [{'auditFailureKind':'TRACE'}, {'auditFailureKind':'PAINT'}],
                       [{'auditFailureKind':['TRACE']}], []):
            self.assertEqual(audit_failure_suffix(audits), 'AUDIT_ERROR')

    @unittest.skipUnless(shutil.which('node'), 'Node unavailable')
    def test_real_node_classifier_redacts_text(self):
        messages = ['NO_TRACE https://private.example/path', 'NO_FCP', 'NO_SCREENSHOTS',
                    'timed out', 'trace timed out', 'unknown https://private.example', None,
                    'Something went wrong with recording the trace (NO_NAVSTART)',
                    'NO_TRACING_STARTED', 'NO_NAVSTART NO_TRACING_STARTED']
        script = NODE_AUDIT_DIAGNOSTICS + '\nconsole.log(JSON.stringify(' + json.dumps(messages) + '.map(auditFailureKind)));'
        result = subprocess.run(['node', '--input-type=module', '--eval', script], capture_output=True, text=True, check=True, timeout=10)
        self.assertEqual(json.loads(result.stdout), [
            'TRACE_NO_TRACE', 'PAINT', 'SCREENSHOT', 'TIMEOUT', 'UNKNOWN', 'UNKNOWN', None,
            'TRACE_NO_NAVSTART', 'TRACE_NO_TRACING_STARTED', 'TRACE',
        ])
        self.assertNotIn('private', result.stdout)

    def test_unavailable_reason_integration(self):
        from ax_web_inspector.checks.performance_status import unavailable_reason
        from ax_web_inspector.score_policy import LAB_TARGETS
        audits = {key:dict(errorMessage=True, auditFailureKind='TRACE') for key in LAB_TARGETS}
        self.assertEqual(unavailable_reason(audits), 'LIGHTHOUSE_METRICS_UNAVAILABLE_AUDIT_TRACE')
        for audit in audits.values():
            audit['auditFailureKind'] = 'TRACE_NO_NAVSTART'
        self.assertEqual(unavailable_reason(audits), 'LIGHTHOUSE_METRICS_UNAVAILABLE_AUDIT_TRACE_NO_NAVSTART')
        audits[next(iter(audits))]['auditFailureKind'] = 'UNKNOWN'
        self.assertEqual(unavailable_reason(audits), 'LIGHTHOUSE_METRICS_UNAVAILABLE_AUDIT_ERROR')
        del audits[next(iter(audits))]
        self.assertEqual(unavailable_reason(audits), 'LIGHTHOUSE_METRICS_UNAVAILABLE')
