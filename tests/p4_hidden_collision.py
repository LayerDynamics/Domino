"""Run python3 -B tests/p4_hidden_collision.py for the native hidden-solid test.

This deliberately fails both normal FreeCAD collision macros on a private
assembly. A failure without a measured intersection for the injected pair
is not sufficient. The regular integrated sweep covers the untouched model.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'mechanical/domino-p4-electronics.FCStd'
FREECAD = Path(os.getenv('FREECAD_BIN_DIR',
                         '/Applications/FreeCAD-26.3RC1.app/Contents/Resources/bin')) / 'freecadcmd'
MOVING = 'HeadSpliceReturn'
FIXED = 'DistributionReturn'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inject(source, target):
    import FreeCAD as App

    doc = App.openDocument(str(source))
    block = doc.getObject(MOVING)
    anchor = doc.getObject(FIXED)
    if block not in doc.HeadPackaging.Group or not block.Visibility or not anchor.Visibility:
        raise ValueError('Expected an installed, visible head and torso junction pair')
    if not math.isclose(block.Shape.common(anchor.Shape).Volume, 0, abs_tol=1e-6):
        raise ValueError('Unexpected baseline collision')
    # Shift two actual four-millimetre cubes into a 2 x 4 x 4 mm overlap.
    pose = block.Placement
    pose.Base += anchor.Shape.CenterOfMass - block.Shape.CenterOfMass + App.Vector(2, 0, 0)
    block.Placement = pose
    block.Visibility = False
    doc.recompute()
    doc.saveAs(str(target))
    App.closeDocument(doc.Name)
    doc = App.openDocument(str(target))
    block = doc.getObject(MOVING)
    anchor = doc.getObject(FIXED)
    overlap = block.Shape.common(anchor.Shape).Volume
    if block.Visibility or not anchor.Visibility or not math.isclose(overlap, 32, abs_tol=1e-6):
        raise ValueError(('Unexpected saved fixture', block.Visibility, anchor.Visibility, overlap))
    App.closeDocument(doc.Name)
    print('READY hidden pair 32 mm3', flush=True)


def main():
    base = Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'p4/hidden-collision'
    base.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=base))
    print('Evidence', work, flush=True)
    revision = digest(MODEL)
    source = work / 'clean.FCStd'
    shutil.copyfile(MODEL, source)
    if digest(source) != revision:
        raise RuntimeError('Assembly copy differs from source')
    target = work / 'hidden.FCStd'
    fixture = work / 'inject.FCMacro'
    fixture.write_text(
        'import os, runpy, traceback\nfrom pathlib import Path\ntry:\n'
        f"    runpy.run_path({str(Path(__file__).resolve())!r})['inject']("
        f"Path({str(source)!r}),Path({str(target)!r}))\n"
        'except BaseException:\n    traceback.print_exc()\n    os._exit(2)\n')

    def run(name, macro, **settings):
        out = work / name
        (out / 'home').mkdir(parents=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith('P4_')}
        env.update(P4_OUT=str(out), P4_MODEL=str(target), P4_BATCH='1',
                   FREECAD_USER_HOME=str(out / 'home'), PYTHONDONTWRITEBYTECODE='1',
                   PYTHONOPTIMIZE='0', **settings)
        with (out / 'console.log').open('w') as log:
            result = subprocess.run([FREECAD, macro], cwd=ROOT, env=env, stdout=log,
                                    stderr=subprocess.STDOUT, timeout=1200)
        return result.returncode

    if run('inject', fixture) or 'READY hidden pair 32 mm3' not in (work / 'inject/console.log').read_text():
        raise RuntimeError(f'Failed to create hidden fixture in {work}')
    signature = digest(target)

    def check(name):
        # Upright is shared across all motion paths.
        params = {'P4_PATHS': 'sleep', 'P4_SAMPLES': '0'} if name == 'motion' else {}
        code = run(name, ROOT / f'tools/p4-{name}-check.FCMacro', **params)
        log = (work / name / f'{name}.log').read_text()
        matches = [line for line in log.splitlines() if line.startswith('HIT ')
                   and {MOVING, FIXED} == set(line.split()[-3:-1])]
        if (code != 1 or signature not in log or 'Traceback' in log or len(matches) != 1
                or not math.isclose(float(matches[0].split()[-1]), 32, abs_tol=1e-5)):
            raise RuntimeError((name, code, matches, work))
        print('PASS', name, 'exit', code, matches[0], flush=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(check, ('motion', 'static')))
    if digest(MODEL) != revision or digest(target) != signature:
        raise RuntimeError('Input geometry changed during verification')
    print('Unchanged canonical assembly', revision)


if __name__ == '__main__':
    main()
