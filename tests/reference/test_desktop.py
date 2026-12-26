import subprocess
import unittest
from unittest.mock import patch
from desktop import board


class HardwareFeedback(unittest.TestCase):
    @patch.dict("os.environ", ANDROID_SERIAL="")
    @patch("desktop.subprocess.run")
    def test_missing_serial(self, run):
        self.assertTrue(board("greet")["offline"])
        run.assert_not_called()

    @patch.dict("os.environ", ANDROID_SERIAL="test-uno")
    @patch('desktop.subprocess.run')
    def test_acceptance(self, run):
        for code, output, expected in [
            (0,'{"version":1,"accepted":true}',True),
            (0,'{}{}',False),
            (1,'{"version":1,"accepted":true}',False),
            (0,'I02 eyes up',False)]:
            run.return_value=subprocess.CompletedProcess([],code,output)
            self.assertEqual(board('greet')['accepted'],expected)
        self.assertEqual(run.call_args[0][0][1:3],['-s','test-uno'])
        with self.assertRaises(ValueError):
            board('greet extra')

    @patch.dict("os.environ", ANDROID_SERIAL="test-uno")
    @patch('desktop.subprocess.run',side_effect=subprocess.TimeoutExpired('adb',34))
    def test_timeout(self, run):
        self.assertFalse(board('greet')['accepted'])
        run.assert_called_once()
