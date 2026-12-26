"""Run all five P4 paths with one shared neutral sample in isolated FreeCAD processes."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import p4_verify
import os
from pathlib import Path
import subprocess

model = Path(os.environ['P4_MODEL']).resolve()
digest = hashlib.sha256(model.read_bytes()).hexdigest()
out = Path(os.environ['P4_OUT']).resolve()
fc = Path(os.getenv('FREECAD_BIN_DIR','/Applications/FreeCAD-26.3RC1.app/Contents/Resources/bin'))
macro = Path(__file__).with_name('p4-motion-check.FCMacro').resolve()
paths = ['sleep','look_pos','look_neg','low_yaw_pos','low_yaw_neg']
expected = {('sleep',0)} | {(p,i) for p in paths for i in range(1,13)}

def run(job):
    path, samples = job
    folder = out / f'{path}-{samples[0]}'
    folder.mkdir(parents=True,exist_ok=False)
    (folder/'home').mkdir()
    env = dict(os.environ,P4_STEPS='12',P4_GAPS='1',P4_PATHS=path,
               P4_SAMPLES=','.join(map(str,samples)),P4_OUT=str(folder),
               FREECAD_USER_HOME=str(folder/'home'))
    env.pop('P4_TARGETS',None)
    with (folder/'console').open('w') as console:
        result = subprocess.run([fc/'freecadcmd',macro],env=env,stdout=console,stderr=subprocess.STDOUT)
    log = folder/'motion.log'
    data = log.read_text() if log.exists() else ''
    print(folder.name,result.returncode,data.count('POSE_DONE'),flush=True)
    errors = []
    p4_verify._inspect(folder/'console', [], errors)
    p4_verify._inspect(log, [digest, 'Detected overlaps 0', 'Unresolved geometry []'], errors)
    if errors:
        raise RuntimeError(f'{folder}: {errors}')
    return result.returncode,data

jobs = [(p,list(range(12,0,-2))) for p in paths]
jobs += [(p,list(range(11,0,-2))+([0] if p=='sleep' else [])) for p in paths]
with ThreadPoolExecutor(max_workers=int(os.getenv('P4_JOBS','6'))) as pool:
    results = list(pool.map(run,jobs))
data = '\n'.join(text for _,text in results)

done = [(line.split()[1],int(line.split()[2])) for line in data.splitlines() if line.startswith('POSE_DONE ')]
summary = f'{model} {digest} Completed poses {len(done)} Missing {sorted(expected-set(done))}'
(out/'motion.log').write_text(data+'\n'+summary+'\n')
print(summary)
print('Detected overlaps',data.count('HIT '))
assert hashlib.sha256(model.read_bytes()).hexdigest()==digest
assert set(done)==expected and len(done)==61
assert all(code==0 and digest in text and 'Detected overlaps 0' in text
           and 'Unresolved geometry []' in text for code,text in results)
