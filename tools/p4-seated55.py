"""Build the seated P55 study from the independently checked Power54 trial."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import argparse
import json
import runpy
import sys

import p4
import p4_motor_clearance as motor

power = runpy.run_path(str(Path(__file__).with_name('p4-power52.py')))
run = power['run']


def check_source(base):
    for name in power['NAMES']:
        manifest=json.loads((base/(name+'.json')).read_text())
        if manifest['errors'] or power['inventory'](name)!=manifest['sources']:
            raise ValueError(name+' source mismatch')
        if p4.digest(base/(name+'.step'))!=manifest['step']:
            raise ValueError(name+' STEP mismatch')


def wrist(model):
    log,=(model.parent/'checks/motion').glob('*/motion.log')
    data=log.read_text()
    if p4.digest(model)+' Completed poses 61 Missing []' not in data or 'Detected overlaps 0' not in data:
        raise ValueError('Stale or incomplete motion run')
    rows=sorted(row for row in data.splitlines() if ' wrist ' in row)
    if len(rows)!=61:
        raise ValueError('Missing wrist samples')
    return rows


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    source=args.source.resolve()
    base=source.parent
    out=args.out.resolve()
    if not out.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()) or out.is_relative_to(p4.ROOT):
        raise ValueError('Choose a new trial outside the checkout under ~/.domino')
    check_source(base)
    old=wrist(source)
    original=p4.digest(source)
    (out/'home').mkdir(parents=True,exist_ok=False)
    p4.MODEL=out/'Power55.FCStd'
    p4.HOME=out/'checks'
    result=run([p4.FC/'freecadcmd',p4.TOOLS/'p4-seated55.FCMacro'],out/'build.log',
               P4_MODEL=str(source),P4_OUT=str(out),FREECAD_USER_HOME=str(out/'home'))
    if 'PASS reopened P55 '+p4.digest(p4.MODEL)+' 401 features' not in result:
        raise ValueError('Missing readback')
    print('Reopened',p4.MODEL,p4.digest(p4.MODEL),flush=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs={name:pool.submit(p4.check,name,True) for name in
              ('motion','cables','static','installation','layout','service','prints')}
        status={name:f.result() for name,f in jobs.items()}
    print(status,flush=True)
    if any(status.values()) or old!=wrist(p4.MODEL):
        raise ValueError('Assembly checks or wrist transform comparison failed')
    power['compare'](base/'checks',p4.HOME,refresh=True)
    check_source(base)
    if original!=p4.digest(source):
        raise ValueError('Reference changed')
    print('PASS seated geometry 61 poses and 0 intersections',flush=True)


if __name__=='__main__':
    sys.exit(main())
