"""Report native per-pose distances to the fitted board and the P53 additions."""
from pathlib import Path
import csv
import os
import subprocess

ADDED = ('C710','C711','C712','D702','U704','U705',*(f'R{i}' for i in range(715,722)))
EXPECTED = {('sleep',0)} | {(s,j) for j in range(1,13) for s in
                             ('look_pos','look_neg','sleep','low_yaw_pos','low_yaw_neg')}


def read_distances(path, targets):
    rows = {}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = row['path'],int(row['sample']),row['target']
            gap = float(row['distance_mm'])
            if key in rows or not 0 < gap < float('inf') or not row['nearest_moving_part']:
                raise ValueError((path,key,row))
            rows[key] = gap,row['nearest_moving_part']
    if set(rows) != {(s,j,t) for s,j in EXPECTED for t in targets}:
        raise ValueError(f'{path} incomplete target or pose coverage')
    return rows


def compare(folder, filtered=False):
    old = read_distances(folder/'old/motor.csv',('Motor51','Entry'))
    new = read_distances(folder/'new/motor.csv',('Motor51','Entry','Added'))
    with (folder/'motor-comparison.csv').open('w',newline='') as stream:
        writer = csv.writer(stream)
        rev=54 if filtered else 53
        writer.writerow(['path','sample','target',f'P{rev-1}_mm',f'P{rev}_mm','delta_mm',f'nearest_P{rev}'])
        for key,(gap,nearest) in sorted(new.items()):
            before = old[key][0] if key in old else None
            writer.writerow([*key,before,gap,None if before is None else gap-before,nearest])
    for target in ('Motor51','Entry','Added'):
        minimum,key,part=min((gap,key,part) for key,(gap,part) in new.items() if key[2]==target)
        print(target,'minimum mm',minimum,'pose',key[:2],'nearest',part)
    delta=min(new[k][0]-gap for k,(gap,_) in old.items())
    print('Maximum baseline clearance loss mm',max(0,-delta))
    if delta < -1e-5:
        raise ValueError('Lost motor clearance')
    print('poses_checked='+str(len(EXPECTED)))
    print('motor_distances='+str(len(new)))


def measure(folder, before, after, cli, freecad, board, run, baseline=None, filtered=False):
    refs=folder/'refs'
    refs.mkdir()
    selected=('L701','D703','C711',*(f'C{i}' for i in range(713,721))) if filtered else ADDED
    for ref in selected:
        run([cli,'pcb','export','step','--no-board-body','--component-filter',ref,
             '--subst-models','-o',refs/(ref+'.step'),board],refs/(ref+'.log'))
    from concurrent.futures import ThreadPoolExecutor
    def measure_path(job):
        name,model,path=job
        out=folder/name/path
        (out/'home').mkdir(parents=True)
        checks=baseline if baseline and name=='old' else model.parent/'checks'
        log,=(checks/'motion').glob('*/motion.log')
        report=run([freecad,Path(__file__).with_name('p4-motor-clearance.FCMacro')],
                   out/'results.log',P4_MODEL=str(model),P4_OUT=str(out),P4_WRIST_LOG=str(log),
                   P4_EXPECTED_REFS=" ".join(selected),P4_REFS=str(refs) if name=='new' else '',
                   P4_MOTOR_PATH=path,FREECAD_USER_HOME=str(out/'home'))
        count=sum(s==path for s,j in EXPECTED)
        if f'PASS direct Motor51 distances {count}' not in report:
            raise RuntimeError(out)
    paths=sorted({s for s,j in EXPECTED})
    jobs=[(n,m,s) for n,m in [('old',before),('new',after)] for s in paths]
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(measure_path,jobs))
    for name in ('old','new'):
        with (folder/name/'motor.csv').open('w',newline='') as stream:
            writer=csv.writer(stream)
            for i,path in enumerate(paths):
                with (folder/name/path/'motor.csv').open(newline='') as src:
                    reader=csv.reader(src)
                    header=next(reader)
                    if not i:
                        writer.writerow(header)
                    for row in reader:
                        if row[0]!=path:
                            raise ValueError(row)
                        writer.writerow(row)
    compare(folder,filtered)
