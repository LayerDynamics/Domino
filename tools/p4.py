#!/usr/bin/env python3
"""Domino hardware workflow. Run from any directory, with python3 -B."""
import argparse
import datetime
import json
import sys
import uuid
import fcntl
from concurrent.futures import ThreadPoolExecutor
import p4_verify

import hashlib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'tools'
MODEL = ROOT / 'mechanical/domino-p4-electronics.FCStd'
HOME = Path(os.environ.get('P4_RUNS', Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'p4')).expanduser().resolve()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def status():
    selected=json.loads((ROOT/'docs/engineering/p4-board-inventory.json').read_text())
    print('Installed',selected['configuration'])
    for path in (MODEL, *(ROOT/'electronics'/(p+'.kicad_pcb') for p in selected['installed'])):
        print(path.relative_to(ROOT), digest(path) if path.is_file() else 'MISSING')

FC = Path(os.getenv('FREECAD_BIN_DIR','/Applications/FreeCAD-26.3RC1.app/Contents/Resources/bin'))
KICAD = Path(os.getenv('KICAD_CONTENTS','/Applications/KiCad/KiCad.app/Contents'))
CAD = {
    'inventory': (None, ['PASS P4 installed PCB inventory 13'], None),
    'cables': ('dsi-check', ['PASS 153 sampled combinations','PASS 4 mm geometric reserve',
                            'Rejected old power route','PASS cassette gauge'], None),
    'layout': ('verify-layout',['PASS open chassis'],None),
    'installation': ('installation-check',['PASS nominal installation'],None),
    'service': ('service',['PASS service gauges'],None),
    'prints': ('print-parity',['DONE 44'],'parity.txt'),
    'static': ('static-check',['0 intersections 0 invalid'],'static.log'),
    'motion': ('motion-check',['Completed poses 61 Missing []','Detected overlaps 0'],'motion.log'),
}


def inputs(name):
    files = [Path(__file__).resolve(), TOOLS/'p4_verify.py']
    if name in ('inventory','strict'):
        import runpy
        sources=runpy.run_path(str(TOOLS/'p4-board-inventory.py'))['sources']
        return files+[ROOT/path for path in sources()]+[KICAD/'MacOS/kicad-cli',FC/'freecadcmd']
    if name in CAD:
        if name in ('motion','installation','service','cables','static'):
            files.extend(TOOLS/p for p in ('p4-direct-audio.py','p4-panel-guide.py','p4-protected-wiring.py','p4-protected-paths.json'))
        files.extend(TOOLS/p for p in ('p4-geometry.py','p4-installed-features.txt'))
        files += [FC/'freecadcmd', MODEL, TOOLS/f'p4-{CAD[name][0]}.FCMacro']
        if name=='motion':
            files.append(Path(sys.executable))
            files.extend(TOOLS/p for p in ('p4-motion-suite.py','p4-neck-feed.py','p4-yaw.py'))
            files.extend(sorted((ROOT/'mechanical/stock/TO-5124RCS').glob('*.stp')))
        if name=='prints':
            files.extend(sorted(p for p in (ROOT/'mechanical/p4-print-stages').iterdir() if p.suffix in ('.stl','.step')))
        if name=='cables':
            files.extend(sorted(TOOLS.glob('p4-dsi-*.py')))
    return files


def execute(name, out):
    model = MODEL
    env = dict(P4_MODEL=str(model), P4_SERVICE=str(model), P4_OUT=str(out),
               P4_BATCH='1', FREECAD_USER_HOME=str(out/'home'),
               P4_PRINT_SRC=str(ROOT/'mechanical/p4-print-stages'),
               PYTHONOPTIMIZE='0', PYTHONDONTWRITEBYTECODE='1')
    if name in CAD:
        macro, markers, report = CAD[name]
        argv = [FC/'freecadcmd', TOOLS/f'p4-{macro}.FCMacro']
        if name=='inventory':
            argv=[sys.executable,'-B',TOOLS/'p4-board-inventory.py',out/'installed']
        if name=='motion':
            argv = [sys.executable, '-B', TOOLS/'p4-motion-suite.py']
    else:
        argv,markers,report=board_command(name,out)
    if name == 'strict':
        env['PATH']=str(KICAD/'MacOS')+os.pathsep+os.environ['PATH']
    return p4_verify.run(argv,out=out,env=env,inputs=inputs(name),required=markers,report=report)


def newest(name):
    return max((p for p in (HOME/name).glob('*') if p.is_dir()),default=None)


def state(name):
    folder = newest(name)
    if not folder:
        return 'unverified'
    try:
        r=json.loads((folder/'result.json').read_text())
        before={str(p): digest(p) for p in inputs(name)}
        if r['inputs']!=before or r['after']!=before:
            return 'stale'
        if r['status']=='failed':
            return 'failed'
        outputs=r['outputs']
        if (r['exit_code']!=0 or r['status']!='passed' or r['errors'] or
                str(folder/'console.log') not in outputs or r['report'] not in outputs or
                any(digest(Path(p))!=h for p,h in outputs.items())):
            return 'incomplete'
        return 'passed'
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return 'incomplete'


def check(name,force):
    if HOME.is_relative_to(ROOT) or not HOME.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()):
        raise ValueError('Set P4_RUNS under ~/.domino outside the checkout')
    HOME.mkdir(parents=True,exist_ok=True)
    with (HOME/(name+'.lock')).open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not force and state(name)=='passed':
            print(name,'unchanged, verified',newest(name))
            return 0
        stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%f')
        out=HOME/name/(stamp+'-'+uuid.uuid4().hex[:8])
        print('Running',name,out,flush=True)
        code=execute(name,out)
        result=state(name)
        print(name,result,flush=True)
        return code or int(result!='passed')

BOARD = ('strict',)
STAGES = {
    'architecture': ('architecture',),
    'selection': ('register',),
    'implementation': (),
    'routed': BOARD,
    'integrated': tuple(CAD),
    'release': ('register', *BOARD, *CAD),
}


def board_command(name,out):
    if name != 'strict':
        raise ValueError(name)
    return ([sys.executable,'-B',TOOLS/'p4-kicad-strict.py',out/'strict'],
            ['projects=14 jobs=27 findings=0'],None)


def dashboard():
    import p4_review
    status()
    for name in (*CAD,*BOARD):
        print(f'{name:14} {state(name):12}',newest(name) or '-')
    for name,report,words in [('static','static.log',('HIT ','END '))]:
        folder=newest(name)
        if folder and (folder/report).is_file():
            for line in (folder/report).read_text(errors='replace').splitlines():
                if any(word in line for word in words):
                    print('Last',name,line.strip())
    register=p4_review.inspect()
    print('Architecture findings',len(register['architecture']),
          'manufacturing findings',len(register['issues']))
    print('Readiness requires independent engineering review. No fabrication authorization.')
    for item in register['components']:
        if item['kind']=='interface':
            print(item['id'],item['level'],item['next'])


def plan(stage,only,paused):
    if paused:
        return ()
    if only:
        allowed=STAGES[stage] if stage!='implementation' else (*CAD,*BOARD)
        if only not in allowed:
            raise ValueError(f'{only} does not belong to {stage}')
        return (only,)
    return STAGES[stage]


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv)
    os.chdir(ROOT)
    commands = {'review': 'p4_review', 'view': 'p4_view'}
    if (TOOLS / 'p4_tasks.py').is_file():
        commands['tasks'] = 'p4_tasks'
    if argv and argv[0] in commands:
        import importlib
        module = commands[argv.pop(0)]
        return importlib.import_module(module).main(argv)
    parser=argparse.ArgumentParser(description=__doc__,epilog=
        'Additional commands: review --help, view --help. No run promotes or fabricates a design.')
    parser.add_argument('command',nargs='?',default='status',choices=('status','plan','run'))
    parser.add_argument('stage',nargs='?',choices=STAGES)
    parser.add_argument('--only',choices=(*CAD,*BOARD))
    parser.add_argument('--force',action='store_true',help='repeat an unchanged check for a specific diagnostic')
    parser.add_argument('--paused',action='store_true',help='suppress all checks, including explicit targets')
    args=parser.parse_args(argv)
    if args.command=='status':
        if args.stage or args.only or args.force:
            parser.error('status is read-only')
        dashboard()
        return 0
    if not args.stage:
        parser.error('select a stage')
    jobs=plan(args.stage,args.only,args.paused or os.getenv('P4_PAUSED')=='1')
    if not jobs:
        print('No checks scheduled. Paused or implementation in progress.')
        return 0
    if args.command=='plan':
        for job in jobs:
            disposition='run'
            if job in (*CAD,*BOARD) and not args.force and state(job)=='passed':
                disposition='reuse'
            print(disposition,job)
        return 0
    import p4_review
    failures=[]
    for job in jobs:
        if job in ('architecture','register'):
            code=p4_review.main(['--strict']+(['--architecture'] if job=='architecture' else []))
            if code:
                failures.append((job,code))
    scheduled=[j for j in jobs if j not in ('architecture','register')]
    # Start the slow independent processes early. Limit memory pressure.
    with ThreadPoolExecutor(max_workers=3) as pool:
        pending={j:pool.submit(check,j,args.force) for j in
                 sorted(scheduled,key=lambda j:j not in ('motion','static','installation'))}
        for job,handle in pending.items():
            code=handle.result()
            if code:
                failures.append((job,code))
    for name in jobs:
        if name in (*CAD,*BOARD) and state(name)!='passed' and not any(j==name for j,_ in failures):
            failures.append((name,1))
    if failures:
        print('Open checks',failures,file=sys.stderr)
        return failures[0][1]
    print('Scheduled checks passed. Physical qualification and release require separate evidence.')
    return 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,KeyError) as exc:
        sys.exit(f'p4.py: {exc}')
