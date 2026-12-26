"""C53 must change charging demand without reducing delivered energy or steady load."""
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rails = runpy.run_path(str(ROOT / 'tools/p4-power52-rails.py'))


class PanelRamp(unittest.TestCase):
    def test_equal_charge(self):
        charge = .000471*1.2*5.1
        for slow in (False,True):
            old,new = [rails['head_ramp'](nf,slow) for nf in (33,47)]
            self.assertGreater(new[0],old[0])
            self.assertLess(new[1],old[1])
            self.assertEqual(new[2],old[2])
            for duration,peak,steady in (old,new):
                delta_i = (peak-steady)*.8*(10.8-.7)/(10.8*5.1)
                self.assertAlmostEqual(delta_i*duration/1000,charge)

    def test_installed_demand(self):
        _,peak,steady = rails['head_ramp'](47)
        self.assertAlmostEqual(peak,rails['HF']['FULL_HEAD_W'])
        self.assertAlmostEqual(steady,25/.9+10.8*(5.1/(.8*10.1)+.010))
        self.assertAlmostEqual(rails['head_ramp'](33)[1],rails['HEAD'])
