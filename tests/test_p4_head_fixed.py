"""Head branch screens use independent upper bounds including uncertainty."""
import runpy
import unittest
from pathlib import Path

spec = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                           'electronics/DominoP4/Power/Panel51/check.py'))


class HeadFixed(unittest.TestCase):
    def test_board(self):
        reference, estimate = spec['copper_screen']()
        self.assertLess(estimate, reference)
        self.assertLess(estimate, 9)

    def test_independent_upper_bounds(self):
        caps = [32, 9, 9, 7.8]
        check = spec['screen_fixed']
        check(caps, 46.2)
        for idx in range(len(caps)):
            bad = caps.copy()
            bad[idx] += .001
            with self.assertRaises(ValueError):
                check(bad, 40)
        for bad in (46.201, 47.2, 0, float('nan')):
            with self.assertRaises(ValueError):
                check(caps, bad)

    def test_life_limits(self):
        for aged,limit in [(False,104), (True,204)]:
            for branch in ['HeadAudio','HeadPanel']:
                spec['screen_source'](11.88,12.66,limit,53.4,1690,aged=aged,branch=branch)
                with self.assertRaises(ValueError):
                    spec['screen_source'](11.88,12.66,limit+.001,53.4,1690,aged=aged,branch=branch)
