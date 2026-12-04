import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from ax_web_inspector.checks.runtime_probe import probe_runtime
from ax_web_inspector.scope import ScopeError


class ProbeTests(unittest.TestCase):
    def test_success_and_sanitized_environment(self):
        with tempfile.TemporaryDirectory() as d:
            node = Path(d) / 'node'; node.touch()
            with patch.dict(os.environ, {'NODE_OPTIONS':'invalid','NODE_PATH':'invalid','NODE_USE_ENV_PROXY':'1'}), patch('ax_web_inspector.checks.runtime_probe.subprocess.run', return_value=subprocess.CompletedProcess([],0,b'AXWI_RUNTIME_READY')) as run:
                probe_runtime(node, d)
                self.assertTrue(all(k not in run.call_args.kwargs['env'] for k in ('NODE_OPTIONS','NODE_PATH','NODE_USE_ENV_PROXY')))
                self.assertEqual(run.call_args.kwargs['timeout'],15)

    def test_failure_codes_and_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            node = Path(d) / 'node'; node.touch()
            for code, output, error in [(21,b'', 'LIGHTHOUSE_NODE_UNSUPPORTED'),(22,b'', 'LIGHTHOUSE_DEPENDENCIES_UNAVAILABLE'),(0,b'bad','LIGHTHOUSE_DEPENDENCIES_UNAVAILABLE')]:
                with patch('ax_web_inspector.checks.runtime_probe.subprocess.run', return_value=subprocess.CompletedProcess([],code,output)), self.assertRaisesRegex(ScopeError,error):
                    probe_runtime(node,d)
            with patch('ax_web_inspector.checks.runtime_probe.subprocess.run', side_effect=subprocess.TimeoutExpired([],15)), self.assertRaisesRegex(ScopeError,'LIGHTHOUSE_PREFLIGHT_TIMEOUT'):
                probe_runtime(node,d)
            with self.assertRaisesRegex(ScopeError,'LIGHTHOUSE_RUNTIME_MISSING'):
                probe_runtime(node.with_name('missing'),d)

    @unittest.skipUnless(shutil.which('node'),'Node unavailable')
    def test_actual_node_with_missing_dependencies(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ScopeError,'LIGHTHOUSE_(NODE_UNSUPPORTED|DEPENDENCIES_UNAVAILABLE)'):
                probe_runtime(shutil.which('node'),d)
