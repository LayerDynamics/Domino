from companion import Companion
import random
import tempfile
import unittest
from unittest.mock import Mock


class Life(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder=d.name
        self.act=Mock()
        self.bot=Companion(d.name,self.act,random.Random(1),lambda n:n)

    def test_persistence(self):
        initial=self.bot.handle('greet',100)
        after=Companion(self.folder,self.act).handle('status',101)
        for key in self.bot.state.keys()-{'learning'}:
            self.assertEqual(initial[key],after[key])
        self.assertEqual(initial['profile'],after['profile'])
        self.assertEqual(after['greetings'],1)
        self.act.assert_called_once_with(1)

    def test_failure(self):
        self.act.side_effect=TimeoutError
        result=self.bot.handle('greet',100)
        self.assertFalse(result['accepted'])
        self.assertEqual(result['greetings'],0)
        self.act.assert_called_once()

    def test_rest_and_quiet(self):
        self.bot.handle('quiet',100)
        moods=set()
        for n in range(1,50):
            s=self.bot.handle('idle',100+n*60)
            self.assertEqual(s['face'],5)
            self.assertTrue(0<=s['energy']<=100)
            moods.add(s['mood'])
        self.assertIn('resting',moods)
        self.assertIn('curious',moods)
        self.assertNotEqual(self.bot.handle('resume',4000)['face'],5)
        self.act.assert_not_called()
