import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ax_web_inspector.gui_web_finish import filter_findings, _local_directory
from ax_web_inspector.gui_web_host import Session
from ax_web_inspector.scope import ScopeError


class FinishTests(unittest.TestCase):
    def test_full_pagination(self):
        rows = [dict(outcome='FAIL' if i%2 else 'PASS',severity='HIGH',req='R04',page=i%2) for i in range(5000)]
        args = dict(outcome='FAIL',severity='HIGH',req='R04',page=1,offset=2400)
        result = filter_findings(rows,args)
        self.assertEqual((result['total'],result['matched'],len(result['rows'])),(5000,2500,100))
        self.assertTrue(all(r['outcome']=='FAIL' for r in result['rows']))

    def test_invalid_filter(self):
        base = dict(outcome='',severity='',req='',page=-2,offset=0)
        for args in [dict(base,page=True),dict(base,offset=1),dict(base,offset=100),dict(base,req='R99'),dict(base,path='x')]:
            with self.assertRaises(ScopeError):
                filter_findings([],args)

    def test_local_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(_local_directory(folder),Path(folder).resolve())
            with self.assertRaises(ScopeError):
                _local_directory('relative')
            with self.assertRaises(ScopeError):
                _local_directory(Path(folder)/'missing')

    def test_output_dialog_cancel_change_and_busy(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            session = Session(a)
            with patch('ax_web_inspector.gui_web_host.choose_output',return_value=None) as chooser:
                session.command('choose_output')
                self.assertEqual(session.output,Path(a).resolve())
                with self.assertRaises(ScopeError):
                    session.command('choose_output',b)
                self.assertEqual(chooser.call_count,1)
            with patch('ax_web_inspector.gui_web_host.choose_output',return_value=Path(b).resolve()):
                session.command('choose_output')
                self.assertEqual(session.output,Path(b).resolve())
                self.assertIsNone(session.summary)
            session.worker=object()
            with self.assertRaises(ScopeError):
                session.command('choose_output')
            session.worker=None
