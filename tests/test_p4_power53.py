"""Guard Motor51 E against substitution of the unprotected revision or generic C711 lands."""
import csv
from pathlib import Path
import re
import unittest

MOTOR = Path(__file__).resolve().parents[1]/"electronics/DominoP4/Power/Motor51"
CAP = "C3216X5R1E476M160AC"


class MotorProtection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (MOTOR/"Motor51.csv").open(newline="") as stream:
            cls.bom = {r["Refs"]: r for r in csv.DictReader(stream)}
        cls.board = (MOTOR/"Motor51.kicad_pcb").read_text()

    def test_output_stage(self):
        self.assertIn('(gr_text "51 • E"', self.board)
        for ref, part in {"U704":"TPS259814LRPWR", "U705":"TLV431AIDBZR",
                          "C710":"2n2 C0G 25V", "C711":"47u 25V X5R", "D702":"PMEG4030ER"}.items():
            self.assertEqual(self.bom[ref]["Schematic value"], part)
        self.assertIn("pulse", self.bom["R715"]["Schematic value"].lower())
        for i in range(706, 710):
            self.assertIn("25V", self.bom[f"C{i}"]["Schematic value"])

    def test_filter_population(self):
        for ref in ('C713','C714'):
            self.assertEqual(self.bom[ref]['Footprint'],'Motor51:10TPE220MIL')
        self.assertEqual(self.bom['L701']['Footprint'],'Motor51:IHLP4040DZEK1R0M11')
        self.assertEqual(self.bom['D703']['Schematic value'],'PMEG4030ER')
        for i in range(717,721):
            self.assertEqual(self.bom[f'C{i}']['Schematic value'],'47u 25V')

    def test_c711_lands_in_library_and_installed_board(self):
        self.assertEqual(self.bom["C711"]["Value"], CAP)
        self.assertEqual(self.bom["C711"]["Footprint"], "Motor51:"+CAP)
        library = (MOTOR/"Motor51.pretty"/(CAP+".kicad_mod")).read_text()
        placed = [block for block in self.board.split('(footprint "')[1:]
                  if '(property "Reference" "C711"' in block]
        self.assertEqual(len(placed), 1)
        self.assertTrue(placed[0].startswith('Motor51:'+CAP+'"'))
        for block in (library, placed[0]):
            pads = re.findall(r'\(pad "[12]" smd \w+\s+\(at ([-.\d]+) 0(?: [-.\d]+)?\)\s+'
                              r'\(size ([.\d]+) ([.\d]+)\)', block)
            self.assertEqual(len(pads), 2)
            a, b = sorted(tuple(map(float, pad)) for pad in pads)
            gap = b[0]-a[0]-(a[1]+b[1])/2
            self.assertTrue(2 <= gap <= 2.4, gap)
            for _, length, width in (a, b):
                self.assertTrue(1 <= length <= 1.2 and 1.1 <= width <= 1.6)


class MotorClearance(unittest.TestCase):
    def test_motion_coverage_and_regression(self):
        import runpy
        import tempfile
        engine = runpy.run_path(str(MOTOR.parents[3]/'tools/p4_motor_clearance.py'))
        self.assertEqual(len(engine['EXPECTED']), 61)
        with tempfile.TemporaryDirectory() as dirname:
            base = Path(dirname)
            for version, groups in [('old',['Motor51','Entry']), ('new',['Motor51','Entry','Added'])]:
                (base/version).mkdir()
                with (base/version/'motor.csv').open('w', newline='') as f:
                    w=csv.writer(f)
                    w.writerow(['path','sample','target','distance_mm','nearest_moving_part'])
                    for path,j in sorted(engine['EXPECTED']):
                        for target in groups:
                            w.writerow([path,j,target,10,'FrontSpring'])
            compare=engine['compare']
            compare(base)
            current=base/'new/motor.csv'
            rows=current.read_text().splitlines(keepends=True)
            for corrupt in [rows[:-1], rows+rows[:1], rows+[rows[1]],
                            [line.replace('Added,10,','Added,0,') for line in rows],
                            [line.replace('Entry,10,','Entry,9.99,') for line in rows]]:
                current.write_text(''.join(corrupt))
                with self.assertRaises(ValueError):
                    compare(base)
