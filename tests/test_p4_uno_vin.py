"""Synthetic data exercise the VIN importer only. No physical results."""
import io
import runpy
import unittest
from pathlib import Path
from unittest.mock import Mock

vin = runpy.run_path(str(Path(__file__).resolve().parents[1]/'tools/p4-uno-vin.py'))


class TestVin(unittest.TestCase):
    def trace(self, body):
        path=Mock()
        path.open.return_value=io.StringIO('unit,workload,source,time_us,vin_v,vin_a,unc_v,unc_a\n'+body)
        return vin['read_trace'](path)

    def test_monitor(self):
        path=Mock()
        path.open.return_value=io.StringIO(
            'unit,workload,source,time_us,vin_v,a2_v,a3_v,unc_v,unc_a\n'+
            ''.join(f'test,pulse,vin_only,{2*n},12,1.72967,1.65,.01,.12\n' for n in range(50001)))
        data=vin['read_trace'](path,(.003,.07667))
        self.assertAlmostEqual(data['mean_W'],12)
        for args in [(1.65,0,0,.07667),(3.3,1.65,0,.07667),(1.65,1.65,0,0)]:
            with self.assertRaisesRegex(Exception,'CT155'):
                vin['adc73_current'](*args)

    def test_power(self):
        rows=''.join(f'test,pulse,vin_only,{2*n},12,{1+n%2},.01,.02\n' for n in range(50001))
        data=self.trace(rows)
        self.assertAlmostEqual(data['mean_W'],18)
        self.assertAlmostEqual(data['sample_peak_W'],24)
        self.assertAlmostEqual(data['upper_sample_W'],12.01*2.02)

    def test_reject_bad_readings(self):
        first='test,pulse,vin_only,0,12,1,.01,.02\n'
        for bad in ('test,pulse,usb,2,12,1,.01,.02','test,pulse,vin_only,2,nan,1,.01,.02',
                    'test,pulse,vin_only,3,12,1,.01,.02','other,pulse,vin_only,2,12,1,.01,.02'):
            with self.assertRaisesRegex(ValueError,'exclude USB|invalid VIN|mixed run'):
                self.trace(first+bad)

    def test_source(self):
        screen=vin['spec']['stress_source']
        self.assertAlmostEqual(screen(12.35,12.66,2.3,12),12.3224)
        for args in ((12.30,12.66,2.3,11.86),(12.35,12.661,2.3,12),
                     (12.35,12.66,2.31,12),(12.35,12.66,2.3,12.0836)):
            with self.assertRaises(ValueError):
                screen(*args)
