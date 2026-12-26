import unittest
from unittest.mock import Mock
from readiness import attend_once, NotRegistered


class Boot(unittest.TestCase):
    def test_early(self):
        calls=[]
        def call(n):
            calls.append(n)
            if len(calls)<3:
                raise NotRegistered()
        attend_once(call, pause=lambda _: None)
        self.assertEqual(calls,[0,0,0,1])

    def test_lost_reply(self):
        call=Mock(side_effect=[None, TimeoutError()])
        with self.assertRaises(TimeoutError):
            attend_once(call, pause=lambda _: None)
        self.assertEqual([a.args[0] for a in call.call_args_list],[0,1])
