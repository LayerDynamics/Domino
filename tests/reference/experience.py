"""Local deterministic learning. A greeting is evidence of presence, not approval."""
ACTIONS = ('calm','curious','playful')
FEEDBACK = tuple(f'{sign}-{action}' for action in ACTIONS for sign in ('more','less'))
COMMANDS = ('status','greet','quiet','resume','forget-learning') + FEEDBACK
DAY = 86400


def new_learning():
    return dict(schema=1, days={}, episodes=[], preferences={a:0 for a in ACTIONS},
                last_feedback={}, encounters=0, feedback=0, last_encounter=None)


def record(mem, now, kind, detail):
    mem['episodes'].append([now,kind,detail])
    del mem['episodes'][:-64]


def observe(mem, now):
    """One encounter per 15-minute interval. One habit vote per block per day."""
    last=mem['last_encounter']
    if last is not None and 0<=now-last<900:
        return False
    mem['last_encounter']=now
    mem['encounters']+=1
    day=str(now//DAY)
    block=now%DAY//14400
    blocks=mem['days'].setdefault(day,[])
    if block not in blocks:
        blocks.append(block)
    for key in sorted(mem['days'],key=int)[:-28]:
        del mem['days'][key]
    record(mem,now,'met','greeting')
    return True


def teach(mem, command, now):
    if command not in FEEDBACK:
        raise ValueError(command)
    sign,action=command.split('-')
    last=mem['last_feedback'].get(action)
    if last is not None and 0<=now-last<30:
        return 'cooldown'
    old=mem['preferences'][action]
    value=max(-5,min(5,old+(1 if sign=='more' else -1)))
    if old==value:
        return 'limit'
    mem['preferences'][action]=value
    mem['last_feedback'][action]=now
    mem['feedback']+=1
    record(mem,now,'feedback',command)
    return 'saved'


def profile(state, now):
    mem=state['learning']
    block=now%DAY//14400
    history=[v for k,v in mem['days'].items() if 0<now//DAY-int(k)<=28]
    matches=sum(block in v for v in history)
    familiar=matches>=3
    recent=state['greetings']>0 and 0<=now-state['last_greeting']<180
    p=mem['preferences']
    # A small prior keeps every behavior possible even after repeated feedback.
    weights={'calm':100-state['curiosity'], 'curious':state['curiosity'],
             'playful':5+(state['sociability'] if recent else 0)+
             (min(30,matches*6) if familiar else 0)+min(12,len(history)*2)}
    weights={k:round(v*1.35**p[k],3) for k,v in weights.items()}
    return dict(weights=weights, matching_days=matches, familiar=familiar,
                stage='familiar' if len(history)>=7 else 'settling in' if len(history)>=2 else 'exploring',
                preferences=p, encounters=mem['encounters'], feedback=mem['feedback'],
                episodes=mem['episodes'][-6:])


def choose(state, now, rng):
    w=profile(state,now)['weights']
    return rng.choices(list(w),weights=list(w.values()),k=1)[0]
