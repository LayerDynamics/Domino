"""Process-level regression controls for tools/p4_verify.py."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import p4_verify


class ProducerTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.model = self.root / "revision with spaces"
        self.model.write_bytes(b"one")
        self.out = self.root / "run"

    def verify(self, program, **args):
        options = dict(out=self.out, inputs=[self.model],
                       required=["PASS cassette", "Detected overlaps 0"],
                       env={"MODEL": str(self.model), "RUN": str(self.out)})
        options.update(args)
        return p4_verify.run([sys.executable, "-c", program], **options)

    def result(self):
        return json.loads((self.out / "result.json").read_text())

    def test_producer_failure_survives_log_inspection(self):
        code = self.verify("print('PASS cassette'); print('Detected overlaps 0'); raise SystemExit(19)")
        self.assertEqual(code, 19)
        self.assertEqual(self.result()["exit_code"], 19)
        self.assertEqual(self.result()["status"], "failed")
        self.assertIn("PASS cassette", (self.out / "console.log").read_text())

    def test_report_and_model_identity(self):
        code = self.verify(
            "import os, pathlib; root=pathlib.Path(os.environ['RUN']); "
            "(root/'run.log').write_text('PASS cassette\\nDetected overlaps 0\\n')",
            report=Path("run.log"))
        result = self.result()
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["inputs"], result["after"])
        self.assertEqual(result["inputs"][str(self.model)], hashlib.sha256(b"one").hexdigest())
        self.assertEqual(result["outputs"][str(self.out / "run.log")],
                         hashlib.sha256((self.out / "run.log").read_bytes()).hexdigest())

    def test_cannot_reuse_directory(self):
        self.assertEqual(self.verify("print('PASS cassette Detected overlaps 0')"), 0)
        before = self.result()
        self.assertNotEqual(self.verify("raise SystemExit(50)"), 0)
        self.assertEqual(self.result(), before)

    def test_stale_report_never_runs_producer(self):
        old = self.root / "old"
        old.write_text("PASS cassette Detected overlaps 0")
        self.assertNotEqual(self.verify("raise SystemExit(20)", report=old), 0)
        self.assertIsNone(self.result()["exit_code"])

    def test_rejects_false_positive_results(self):
        for index, line in enumerate([
                "Traceback (most recent call last):",
                "Exception while processing file: check.FCMacro",
                "AssertionError: example", "HIT A B", "Detected overlaps 1",
                "Unresolved geometry ['screw']", "END 10 candidates 3 intersections",
                "ValueError: missing model", "10:37:01 FAIL service", "Found 7 DRC violations",
                "FAIL", "ERROR: corrupted", "NOT PASS cassette"]):
            with self.subTest(line=line):
                code = self.verify(
                    f"print('PASS cassette Detected overlaps 0'); print({line!r})",
                    out=self.root / str(index))
                self.assertNotEqual(code, 0)

    def test_requires_both_complete_markers(self):
        for index, text in enumerate(["", "PASS cassette", "BYPASS cassette Detected overlaps 0",
                                      "PASS cassette Detected overlaps 01"]):
            with self.subTest(text=text):
                self.assertNotEqual(self.verify(f"print({text!r})", out=self.root / str(index)), 0)

    def test_stdout_does_not_substitute_for_missing_report(self):
        self.assertNotEqual(self.verify("print('PASS cassette Detected overlaps 0')",
                                        report=Path("log")), 0)
        self.assertEqual(self.result()["exit_code"], 0)
        self.assertEqual(self.result()["status"], "failed")

    def test_report_does_not_mask_stderr(self):
        code = self.verify(
            "import sys, os, pathlib; root=pathlib.Path(os.environ['RUN']); "
            "(root/'log').write_text('PASS cassette Detected overlaps 0'); "
            "print('Traceback (most recent call last):', file=sys.stderr)",
            report=Path("log"))
        self.assertNotEqual(code, 0)

    def test_mutation(self):
        self.assertNotEqual(self.verify(
            "import os,pathlib; pathlib.Path(os.environ['MODEL']).write_bytes(b'two'); "
            "print('PASS cassette Detected overlaps 0')"), 0)
        self.assertNotEqual(self.result()["inputs"], self.result()["after"])

    def test_missing_input(self):
        self.model.unlink()
        self.assertNotEqual(self.verify("print('PASS cassette Detected overlaps 0')"), 0)
        self.assertIsNone(self.result()["exit_code"])

    def test_missing_producer(self):
        rc = p4_verify.run([self.root / "missing"], out=self.out, inputs=[self.model],
                           required=["PASS"], env={})
        self.assertNotEqual(rc, 0)
        self.assertIsNone(self.result()["exit_code"])
