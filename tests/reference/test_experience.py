import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from companion import Companion
from experience import DAY, observe, profile, choose


class Growth(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.bot=Companion(self.root,Mock(),random.Random(7))
        self.s=self.bot.state
        self.m=self.s['learning']

    def test_upgrade(self):
        old={k:v for k,v in self.s.items() if k!='learning'}
        old.update(greetings=71,last_greeting=2345)
        self.bot.file.write_text(json.dumps(old))
        bot=Companion(self.root,Mock())
        self.assertTrue(all(bot.state[k]==v for k,v in old.items()))
        self.assertEqual(bot.state['learning']['encounters'],0)

    def test_one_visit(self):
        for t in (10,11,200,800):
            self.bot.handle('greet',t)
        self.assertEqual(self.m['encounters'],1)
        self.assertEqual(self.m['feedback'],0)
        self.assertEqual(self.s['greetings'],4)

    def test_habit_ages_out(self):
        for day in range(3):
            observe(self.m,day*DAY+130)
        self.assertFalse(profile(self.s,DAY*2+150)['familiar'])
        self.assertTrue(profile(self.s,DAY*3+150)['familiar'])
        self.assertFalse(profile(self.s,DAY*3+15000)['familiar'])
        self.assertFalse(profile(self.s,DAY*31)['familiar'])

    def test_learning(self):
        def sample():
            rng=random.Random(123)
            return sum(choose(self.s,600,rng)=='playful' for _ in range(1000))
        before=sample()
        self.assertEqual(self.bot.handle('more-playful',1)['result'],'saved')
        self.assertEqual(self.bot.handle('more-playful',2)['result'],'cooldown')
        for i in range(1,10):
            self.bot.handle('more-playful',1+i*40)
        self.assertEqual(self.m['preferences']['playful'],5)
        self.assertGreater(sample(),before)
        after=Companion(self.root,Mock())
        self.assertEqual(after.state,self.s)
        self.assertEqual(after.handle('less-playful',700)['profile']['preferences']['playful'],4)

    def test_retention(self):
        for n in range(400):
            observe(self.m,DAY*n)
        self.assertEqual(len(self.m['episodes']),64)
        self.assertEqual(len(self.m['days']),28)
        self.assertEqual(self.m['encounters'],400)
        self.bot.handle('forget-learning',DAY*401)
        self.assertEqual(self.s['learning']['episodes'],[])

    def test_no_learning_on_failure_or_poll(self):
        self.bot.pulse.side_effect=TimeoutError
        before=self.bot.file.read_bytes()
        self.bot.handle('status',2)
        self.bot.handle('greet',3)
        self.assertEqual(self.bot.file.read_bytes(),before)
