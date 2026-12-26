from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import p4


class Workflow(unittest.TestCase):
    def test_pause_and_stages(self):
        self.assertEqual(p4.plan('implementation',None,False),())
        self.assertEqual(p4.plan('implementation','service',False),('service',))
        self.assertEqual(p4.plan('routed',None,False),p4.BOARD)
        self.assertEqual(set(p4.plan('integrated',None,False)),set(p4.CAD))
        with self.assertRaises(ValueError):
            p4.plan('routed','motion',False)
        with patch.dict(os.environ,P4_PAUSED='1'), patch.object(p4,'check') as check:
            for stage in p4.STAGES:
                self.assertEqual(p4.main(['run',stage,'--force']),0)
            check.assert_not_called()

    def test_motion_dependencies(self):
        names={f.name for f in p4.inputs('motion')}
        self.assertTrue({'p4-neck-feed.py','p4-yaw.py','p4-motion-suite.py'} <= names)
        self.assertTrue(any(n.endswith('.stp') for n in names))
        self.assertEqual(p4.CAD['motion'][2],'motion.log')

    def test_reuse_and_invalidation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            src=root/'source'
            src.write_text('a')
            def execute(name,out):
                return p4.p4_verify.run([sys.executable,'-c','print("GOOD")'],
                    out=out,env={},inputs=[src],required=['GOOD'])
            with patch.dict(os.environ, DOMINO_HOME=str(root/'.domino')), patch.object(Path,'home',return_value=root), patch.object(p4,'HOME',root/'.domino'), \
                    patch.object(p4,'inputs',return_value=[src]), patch.object(p4,'execute',side_effect=execute) as run:
                self.assertEqual(p4.state('layout'),'unverified')
                self.assertEqual(p4.check('layout',False),0)
                self.assertEqual(p4.check('layout',False),0)
                self.assertEqual(run.call_count,1)
                self.assertEqual(p4.check('layout',True),0)
                self.assertEqual(run.call_count,2)
                src.write_text('b')
                self.assertEqual(p4.state('layout'),'stale')
                src.write_text('a')
                (p4.newest('layout')/'console.log').write_text('modified')
                self.assertEqual(p4.state('layout'),'incomplete')
                (p4.HOME/'layout'/'z-interrupted').mkdir()
                self.assertEqual(p4.state('layout'),'incomplete')

    def test_dashboard(self):
        log=StringIO()
        with redirect_stdout(log):
            self.assertEqual(p4.main(['status']),0)
        self.assertNotIn('HeadHub.kicad_pcb',log.getvalue())
        self.assertEqual(log.getvalue().count('.kicad_pcb '),13)
        self.assertIn('/CT155/CT155.kicad_pcb ',log.getvalue())
        for text in [p4.digest(p4.MODEL),'HeadAKeyed.kicad_pcb','Panel51.kicad_pcb','B46','DSIPower','Architecture findings']:
            self.assertIn(text,log.getvalue())
