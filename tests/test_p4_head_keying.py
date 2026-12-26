"""Guard the production-intent connector selection against PH5 substitutions."""
import csv
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
OPTION = ROOT / "electronics/DominoP4/Head/OptionA"
power = runpy.run_path(str(ROOT / "tools/p4-option-power.py"))
check = power["connector_keying"]


class HeadKeying(unittest.TestCase):
    def setUp(self):
        with (OPTION / "HeadAKeyed.csv").open(newline="") as f:
            self.fp = {r["Refs"]: r["Footprint"] for r in csv.DictReader(f)}

    def test_mic_pair_only_shared_plug(self):
        check(self.fp)
        sockets = [self.fp[f"J{n}"] for n in range(201, 208)]
        self.assertEqual(len(set(sockets)), 6)
        self.assertEqual(self.fp["J202"], self.fp["J203"])

    def test_bom_keying_and_procurement_hold(self):
        parts = power["rows"](OPTION.parents[1] / "BOM.csv")
        population = power["rows"](OPTION / "HeadAKeyed.csv")
        check_bom = power["keyed_bom"]
        check_bom(parts, population, self.fp)
        mic = next(row for row in parts if "J202" in row["References"].split())
        others = [row for row in parts if row is not mic]
        for fault in ({"Part": "B5B-PH-K-S"}, {"Mate": "PHR-5"},
                      {"Qty": "1"}, {"Release": "APPROVED"}, {"Variant": "HeadA"}):
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                check_bom(others + [{**mic, **fault}], population, self.fp)
        for bad in (others, parts + [mic], parts + [
                {**mic, "References": "J202 J203 J204", "Qty": "3", "Part": "B5B-PH-K-S"}]):
            with self.assertRaises(ValueError):
                check_bom(bad, population, self.fp)
        for ref in ("J202", "J203"):
            unsafe = [{**row, "Footprint": self.fp["J204"]} if row["Refs"] == ref else row
                      for row in population]
            with self.subTest(ref=ref), self.assertRaisesRegex(ValueError, "Keyed population mismatch"):
                check_bom(parts, unsafe, self.fp)

    def test_incompatible_mates_rejected(self):
        for dest, source in [("J202", "J204"), ("J203", "J204"), ("J204", "J202"),
                             ("J205", "J207"), ("J207", "J205"), ("J201", "J204")]:
            with self.subTest(dest=dest, source=source), self.assertRaises(ValueError):
                check({**self.fp, dest: self.fp[source]})
