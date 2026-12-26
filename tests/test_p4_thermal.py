"""Black-box checks of the production CSV interface. All waveforms synthetic."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'mechanical/domino-p4-electronics.FCStd'


class ThermalCLI(unittest.TestCase):
    def run_trace(self, change):
        digest = hashlib.sha256(MODEL.read_bytes()).hexdigest()
        rows = [dict(assembly_sha256=digest, unit='synthetic', closed=1,
                     horizontal=1, seconds=i*60, vac=120, hz=60, ac_w=160,
                     amps=12, volts=12.30, air_c=45, tc_c=80) for i in range(31)]
        change(rows)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'fixture.csv'
            with path.open('w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            return subprocess.run([sys.executable, '-B', str(ROOT/'tools/p4-uhp-thermal.py'),
                '--trace', str(path), '--uncertainty', '1'], text=True, capture_output=True)

    def test_119_is_not_120(self):
        r = self.run_trace(lambda rows: [row.update(vac=119) for row in rows])
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('120 VAC', r.stderr)

    def test_actual_data_drives_results(self):
        for watts, loss, tc, margin in [(160,12.4,80,9),(164,16.4,84,5)]:
            r = self.run_trace(lambda rows: [row.update(ac_w=watts,tc_c=tc) for row in rows])
            self.assertEqual(r.returncode, 0, r.stderr)
            for token in ('vac_min=120.000', 'vac_max=120.000', f'peak_loss_W={loss:.3f}',
                          f'tc_margin_C={margin:.3f}', 'air_margin_C=4.000','dc_min_W=147.600'):
                self.assertIn(token,r.stdout)

    def test_no_data_stays_open(self):
        r = subprocess.run([sys.executable, '-B', str(ROOT/'tools/p4-uhp-thermal.py')],
                           text=True, capture_output=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn('OPEN', r.stdout)
        self.assertNotIn('margin', r.stdout)

    def test_nominal_required_and_old_schema_rejected(self):
        r = self.run_trace(lambda rows: [row.update(vac=119.9) for row in rows])
        self.assertEqual(r.returncode, 1)
        self.assertIn('no 120 VAC sample', r.stderr)
        r = self.run_trace(lambda rows: [row.pop('ac_w') for row in rows])
        self.assertEqual(r.returncode, 1)
        self.assertIn('ac_w', r.stderr)

    def test_bad_samples(self):
        for field, value, msg in [('vac',100,'120 VAC'),('vac',121,'120 VAC'),
                ('vac','nan','120 VAC'),('hz',50,'60 Hz'),('ac_w',140,'power'),
                ('ac_w','inf','power'),('closed',0,'installation'),
                ('assembly_sha256','old','stale'),('tc_c',89,'reserve'),
                ('seconds',1,'sample time'),('air_c',50,'temperature')]:
            with self.subTest(field=field,value=value):
                r=self.run_trace(lambda rows: rows[12].update({field:value}))
                self.assertEqual(r.returncode,1,r.stdout)
                self.assertIn(msg,r.stderr)
