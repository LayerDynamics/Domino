"""Differential test fixture. Never connects to live hardware."""
import json, random, tempfile
from companion import Companion

class Draw:
    def choices(self, names, weights, k):
        return random.Random(self.seed).choices(names,weights=weights,k=k)

with tempfile.TemporaryDirectory() as root:
    bot=Companion(root,lambda n:None,random.Random(17))
    bot.state['created']=1
    bot.rng=Draw()
    rows=[bot.state.copy()]
    rows[0]=json.loads(json.dumps(rows[0]))
    cmds=['greet','greet','more-curious','less-playful','quiet','idle','resume']+['idle']*12
    for day in range(40):
        for i,cmd in enumerate(cmds):
            bot.rng.seed=day*100+i
            t=day*86400+20*i+1000
            out=bot.handle(cmd,t)
            rows.append(dict(cmd=cmd,t=t,draw=random.Random(bot.rng.seed).random(),
                             accepted=out['accepted'],state=json.loads(json.dumps(bot.state)),
                             profile=json.loads(json.dumps(out['profile']))))
    print(json.dumps(rows))
