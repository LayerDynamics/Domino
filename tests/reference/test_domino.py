import unittest
from domino import Session


class QuietChat(unittest.TestCase):
    def test_order_and_retry(self):
        s = Session()
        command = "Domino, look at me"
        events = s.request("1", command)
        self.assertEqual([e[2] for e in events], [
            "quiet chat", "eyes up", "tilt toward seated preset",
            "simulated tilt reached", "tilt home", "simulated home", "eyes idle"])
        self.assertEqual(s.request("1", command), [(0, "I01", "duplicate")])
        self.assertEqual(s.request("2", command), events)

    def test_disabled(self):
        events = Session(False).request("2", "domino look at me")
        self.assertFalse(any(i == "I03" for _,i,_ in events))
        self.assertIn("tilt unavailable", [e[2] for e in events])

    def test_unknown(self):
        self.assertEqual(Session().request("3", "move"), [(0, "I01", "unsupported")])
