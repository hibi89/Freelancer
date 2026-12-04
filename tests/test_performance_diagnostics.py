import json
import shutil
import subprocess
import unittest
from ax_web_inspector.checks.performance_diagnostics import NODE_AUDIT_DIAGNOSTICS, audit_failure_suffix


class DiagnosticsTests(unittest.TestCase):
    def test_only_known_unanimous_category(self):
        self.assertEqual(audit_failure_suffix([{'auditFailureKind':'TRACE'}]*5), 'AUDIT_TRACE')
        for audits in ([{}], [{'auditFailureKind':'https://private.example'}],
                       [{'auditFailureKind':'TRACE'}, {'auditFailureKind':'PAINT'}],
                       [{'auditFailureKind':['TRACE']}], []):
            self.assertEqual(audit_failure_suffix(audits), 'AUDIT_ERROR')

    @unittest.skipUnless(shutil.which('node'), 'Node unavailable')
    def test_real_node_classifier_redacts_text(self):
        messages = ['NO_TRACE https://private.example/path', 'NO_FCP', 'NO_SCREENSHOTS',
                    'timed out', 'trace timed out', 'unknown https://private.example', None]
        script = NODE_AUDIT_DIAGNOSTICS + '\nconsole.log(JSON.stringify(' + json.dumps(messages) + '.map(auditFailureKind)));'
        result = subprocess.run(['node', '--input-type=module', '--eval', script], capture_output=True, text=True, check=True, timeout=10)
        self.assertEqual(json.loads(result.stdout), ['TRACE','PAINT','SCREENSHOT','TIMEOUT','UNKNOWN','UNKNOWN',None])
        self.assertNotIn('private', result.stdout)
