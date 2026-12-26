"""Domino board-resident state machine. No input capture or motor control."""
import json
import os
from pathlib import Path
import random
import socket
import sys
import time
import experience as exp

SOCKET = '/tmp/domino.sock'


class Companion:
    def __init__(self, folder, pulse, rng=random, display=None):
        self.file = Path(folder)/'memory.json'
        self.pulse = pulse
        self.rng = rng
        self.display = display
        self.face = None
        if self.file.exists():
            self.state = json.loads(self.file.read_text())
            if self.state['version'] != 1:
                raise ValueError('Unsupported memory version')
        else:
            self.state = dict(version=1, curiosity=rng.randint(35,80), sociability=rng.randint(30,75),
                              greetings=0, idle_events=0, energy=70, mood='awake', quiet=False,
                              last_greeting=0, last_idle=0, last_signal=0, created=int(time.time()))
        if 'learning' not in self.state:
            self.state['learning']=exp.new_learning()
            self.save()
        elif self.state['learning'].get('schema')!=1:
            raise ValueError('Unsupported learning schema')
        self.signal = 'unchecked'

    def save(self):
        temp = self.file.with_suffix('.tmp')
        with temp.open('w') as out:
            json.dump(self.state,out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp,self.file)
        fd = os.open(self.file.parent,os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def send(self, seq):
        try:
            self.pulse(seq)
        except (OSError,RuntimeError,ValueError) as e:
            self.signal = type(e).__name__
            return False
        self.signal = 'acknowledged'
        return True

    def handle(self, command, now):
        s=self.state
        accepted=False
        mem=s['learning']
        result=None
        previous=s['mood']
        if command=='greet':
            accepted=self.send(1)
            if accepted:
                exp.observe(mem,now)
                s.update(greetings=s['greetings']+1, last_greeting=now,
                         mood='engaged', energy=min(100,s['energy']+8))
        elif command=='idle':
            s.update(idle_events=s['idle_events']+1,last_idle=now)
            if s['energy']<25 or (s['mood']=='resting' and s['energy']<65):
                s.update(mood='resting',energy=s['energy']+14)
            else:
                mood=exp.choose(s,now,self.rng)
                s.update(mood=mood,energy=s['energy']-(9 if mood!='calm' else 4))
            if previous!=s['mood'] and (previous=='resting' or s['mood']=='resting'):
                exp.record(mem,now,'energy',s['mood'])
        elif command in exp.FEEDBACK:
            result=exp.teach(mem,command,now)
        elif command=='forget-learning':
            s['learning']=exp.new_learning()
            s['last_greeting']=0
            result='cleared'
        elif command in ('quiet','resume'):
            s['quiet']=command=='quiet'
        elif command!='status':
            raise ValueError('Unsupported command')
        if command!='status' and result not in ('cooldown','limit'):
            self.save()
            self.sync_face()
        public={k:v for k,v in s.items() if k!='learning'}
        return dict(public,profile=exp.profile(s,now),result=result,face=self.face,accepted=accepted,signal=self.signal,tilt='not_configured')


    def sync_face(self):
        if self.display is None:
            return
        s=self.state
        mode=5 if s['quiet'] else {'curious':2,'playful':3,'resting':4}.get(s['mood'],1)
        try:
            self.face=self.display(mode)
        except (OSError,RuntimeError,ValueError):
            self.face=None


def serve():
    from attention import pulse, display
    from readiness import NotRegistered
    def hardware(seq):
        try:
            pulse(seq)
        except NotRegistered as e:
            raise RuntimeError('MCU starting') from e
    def render(mode):
        try:
            return display(mode)
        except NotRegistered as e:
            raise RuntimeError('Matrix starting') from e
    bot=Companion('/state',hardware,display=render)
    bot.sync_face()
    Path(SOCKET).unlink(missing_ok=True)
    server=socket.socket(socket.AF_UNIX)
    server.bind(SOCKET)
    server.listen(4)
    due=time.monotonic()+15
    retry=time.monotonic()+3
    while True:
        if bot.face is None and time.monotonic()>=retry:
            bot.sync_face()
            retry=time.monotonic()+3
        if time.monotonic()>=due:
            bot.handle('idle',int(time.time()))
            due=time.monotonic()+random.randint(45,90)
        server.settimeout(min(3,max(.05,due-time.monotonic())))
        try:
            conn,_=server.accept()
        except TimeoutError:
            continue
        with conn:
            conn.settimeout(2)
            try:
                cmd=conn.recv(32).decode().strip()
                if cmd not in exp.COMMANDS:
                    continue
                result=bot.handle(cmd,int(time.time()))
                conn.sendall(json.dumps(result).encode())
            except (ConnectionError,TimeoutError,UnicodeError):
                pass


if __name__=='__main__':
    if sys.argv[1]=='serve':
        serve()
    else:
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(6)
            client.connect(SOCKET)
            client.sendall(sys.argv[1].encode())
            print(client.makefile().read())
