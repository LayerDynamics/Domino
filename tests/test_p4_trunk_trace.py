"""Exercise the production trace reader using synthetic, isolated controls."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'electronics/DominoP4/Power/HeadFeed/qualify_trunk.py'


class TrunkTrace(unittest.TestCase):
    def test_paired_trace(self):
        digest = hashlib.sha256((ROOT/'mechanical/domino-p4-electronics.FCStd').read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as folder:
            base, hot = [Path(folder)/name for name in ('base.csv','hot.csv')]

            def write(path, temp, unit='fixture', rate=1.90, conflict=False, trim=0):
                with path.open('w', newline='') as stream:
                    out = csv.writer(stream)
                    out.writerow('assembly_sha256 unit aged leg outlet cut_mm insert_mm capture_mm slack_mm temp_c wire_mohm terminal_mohm weld_mohm leg_mohm uncertainty_mohm'.split())
                    for leg, length in [('Positive',74),('Return',89)]:
                        length -= trim
                        copper = length*rate*(1+.004*(temp-20))/304.8
                        for port in ('FT','FM','FH'):
                            delta = (.015 if port=='FT' else -.015) if conflict else 0
                            out.writerow([digest,unit,1,leg,port,length,7,5,3,temp,copper,.30,.08,copper+.38+delta,.005])

            def check(code, message):
                result = subprocess.run([sys.executable,'-B',str(CLI),'--trace',str(base),'--hot-trace',str(hot)],
                                        capture_output=True,text=True)
                self.assertEqual(result.returncode,code,result.stderr)
                self.assertIn(message,result.stdout+result.stderr)

            write(base,85)
            write(hot,106)
            check(0,'105–106 C sample worst')
            write(hot,105,rate=2.02)
            check(1,'wire temperature or loss')
            write(hot,105,unit='other')
            check(1,'different unit')
            write(hot,85)
            check(1,'wire temperature or loss')
            write(hot,105,conflict=True)
            check(1,'inconsistent shared Kelvin sum')

            write(base,85,trim=2)
            write(hot,105,trim=2)
            check(0,'105–106 C sample worst')
            for target, temp in [(base,85),(hot,105)]:
                write(base,85)
                write(hot,105)
                # Both minimum production cuts must now fit. A one-sided
                # change remains inconsistent with the other thermal trace.
                write(target,temp,trim=2)
                check(1,'different unit or termination geometry')
                write(target,temp,trim=2.01)
                check(1,'cut or slack')
                write(target,temp)
                original = target.read_text()
                lines = original.splitlines()
                target.write_text('aged,'+lines[0]+'\n'+'\n'.join('0,'+line for line in lines[1:]))
                check(1,'duplicate CSV columns')
                target.write_text(original.rstrip()+',extra\n')
                check(1,'ragged CSV row')
