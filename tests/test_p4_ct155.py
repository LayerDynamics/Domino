"""Synthetic fault injection for the instrument comparator only."""
import runpy
import os
from pathlib import Path
import unittest

m=runpy.run_path(str(Path(__file__).resolve().parents[1]/'tools/p4-ct155-bench.py'))


def capture(all_rows=False,**overrides):
    keys=m['IDENTITY']+m['READINGS']
    yield ','.join(keys)
    base=['revision','unit','meter','vin_only','test',0,12,1,1.72667,1.65,12.55,11.8,3.1,
          .01,.002,.0002,.01,.01,.01]
    for n in range(50001):
        base[5]=2*n
        sample=dict(zip(keys,base))
        if all_rows or n==300:
            sample.update(overrides)
        yield ','.join(str(sample[k]) for k in keys)


class TestSensor(unittest.TestCase):
    def check(self,**kw):
        return m['compare'](capture(**kw),'revision',0,.07667)

    def test_reference(self):
        result=self.check()
        self.assertEqual(result['mean_W'],12)
        self.assertEqual(result['findings'],[])

    def test_excursion(self):
        result=self.check(a2_v=1.74,head_a=3.20,supply_v=12.4,total_a=12)
        self.assertEqual(len(result['findings']),4)

    def test_invalid(self):
        for change in (dict(source='usb'),dict(unit='swapped'),dict(reference_id='other'),
                       dict(a3_v=0),dict(time_us=605),dict(assembly_sha256='stale'),
                       dict(u_diff_v=0),dict(total_a='nan'),dict(vin_a=4),
                       dict(head_a=.55,u_head_a=.5,total_a=.2),
                       dict(all_rows=True,vin_v=12.60,supply_v=12.41),
                       dict(all_rows=True,vin_a=0,head_a=0,total_a=0,a2_v=1.65)):
            with self.subTest(change=change),self.assertRaises(ValueError):
                self.check(**change)


class TestCarrier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tempfile import TemporaryDirectory
        import os
        directory = Path(os.environ.get('P4_CT_TEST_OUT',Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'ct155'))
        if not directory.resolve().is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()):
            raise ValueError('private evidence required')
        directory.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=directory) as tmp:
            tools=Path(__file__).resolve().parents[1]/'tools'
            power=runpy.run_path(str(tools/'p4-power51.py'))
            cls.checker=staticmethod(power['monitor'])
            export=runpy.run_path(str(tools/'p4-option-power.py'))['export']
            cls.pins,cls.values=export(Path(tmp),'CT155',power['POWER'].parent/'Head/OptionA/CT155/CT155.kicad_sch')

    def test_real_netlist(self):
        self.checker(self.pins,self.values)

    def test_wrong_channel_or_part(self):
        for a,b in [('J155.1','J155.2'),('CT155.3','CT155.4'),('J155.5','J155.4'),
                    ('C1552.1','C1553.1')]:
            pins=self.pins.copy()
            pins[a],pins[b]=pins[b],pins[a]
            with self.assertRaises(ValueError):
                self.checker(pins,self.values)
        for key,value in [('J155','BM04B-SRSS-TB'),('C1552','47nF'),('CT155','HO 10-P/SP33')]:
            with self.assertRaises(ValueError):
                self.checker(self.pins,{**self.values,key:value})

    def test_cancelled_primary_or_bad_mate(self):
        from unittest.mock import patch
        read=self.checker.__globals__['rows']
        for field,value in [('through_return','1'),('positive_to','JANALOG.7'),
                            ('turns','2'),('Mate','SHR-04V-S')]:
            def inject(filename):
                rows=read(filename)
                if filename.endswith('current.csv') and field!='Mate':
                    rows[0][field]=value
                if filename.endswith('BOM.csv') and field=='Mate':
                    next(r for r in rows if r['References']=='J155')[field]=value
                return rows
            with patch.dict(self.checker.__globals__,rows=inject),self.assertRaises(ValueError):
                self.checker(self.pins,self.values)
