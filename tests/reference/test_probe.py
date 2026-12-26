import io
import runpy
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch


class Probe(unittest.TestCase):
    def test_probe(self):
        for result, message in [(1, "RPC accepted"), (2, "Unconfirmed"), (TimeoutError(), "Unconfirmed")]:
            utils = MagicMock()
            utils.Bridge.call.side_effect = [result]
            utils.App.run.side_effect = lambda user_loop: (user_loop(), user_loop())
            output = io.StringIO()
            with patch.dict("sys.modules", {"arduino": MagicMock(), "arduino.app_utils": utils}), patch("time.sleep"), redirect_stdout(output):
                runpy.run_path(str(Path(__file__).resolve().parents[2] / "tools/app_lab_probe.py"))
            utils.Bridge.call.assert_called_once_with("domino_attend", 1, timeout=2)
            self.assertIn(message, output.getvalue())
