import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p4_cables as cables


class CableScreen(unittest.TestCase):
    def test_inventory(self):
        model=Path(__file__).resolve().parents[1]/'mechanical/domino-p4-electronics.FCStd'
        report=cables.audit(model,'test',{},lambda source:False)
        self.assertTrue({'DSIRibbon','DSIPower','Head12Supply','CSIFlexLoop'} <= set(report['candidates']))
        self.assertEqual(len(report['findings']),len(report['candidates']))

    def test_limits(self):
        # Synthetic boundary fixture, independent of the supplied ribbon.
        row=dict(stock_mm=100,insert_a_mm=3,insert_b_mm=4,stiffener_a_mm=7,
                 stiffener_b_mm=7,straight_a_mm=4,straight_b_mm=3,required_free_mm=88,
                 reserve_mm=5,supplier_radius_mm=8,inside_radius_mm=8)
        row.update(dict.fromkeys(('seating','strain_relief','torsion','clearance','service','motion'),'pass'))
        self.assertEqual(list(cables.limits(row)),[])
        for key,value in dict(straight_a_mm=3,straight_b_mm=2,stock_mm=99,reserve_mm=0,
                              inside_radius_mm=7,supplier_radius_mm=None,insert_a_mm=-1,
                              motion='failed',required_free_mm=float('nan')).items():
            with self.subTest(field=key):
                self.assertTrue(list(cables.limits(dict(row,**{key:value}))))
