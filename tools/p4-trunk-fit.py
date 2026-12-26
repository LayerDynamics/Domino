"""Run with FreeCAD Python. Check two-sided cut error and opposing splice shifts.
This is a necessary geometry screen only. Use supplier tolerances in mm.
"""
import FreeCAD as App
import Part
import argparse
import hashlib
import math
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parents[1]
TRUNK = runpy.run_path(str(ROOT/'electronics/DominoP4/Power/HeadFeed/qualify_trunk.py'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cut-error', type=float, required=True)
    parser.add_argument('--inward', type=float, required=True)
    parser.add_argument('--route-growth', type=float, required=True)
    args = parser.parse_args()
    if any(not math.isfinite(v) or v < 0 for v in vars(args).values()):
        parser.error('expected finite nonnegative bounds in mm')
    path = TRUNK['MODEL']
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    print('assembly_sha256='+digest, vars(args))
    lengths = TRUNK['routes']()
    doc = App.openDocument(str(path))
    try:
        issues = []
        shapes = []
        for leg, maximum in TRUNK['CUT'].items():
            minimum = lengths[leg] + 18 + args.route_growth
            window = maximum - minimum
            print(leg, 'cut_min_exclusive_mm', minimum, 'max_mm', maximum,
                  'symmetric_error_exclusive_mm', window/2)
            if window <= 2*args.cut_error + 1e-9:
                issues.append(leg+' cut')
            shape = doc.getObject('DCSplice'+leg).Shape.copy()
            if not shape.isValid() or not shape.Solids:
                raise ValueError('invalid splice '+leg)
            shapes.append(shape)
        a,b = sorted(shapes, key=lambda s:s.BoundBox.YMin)
        gap = b.BoundBox.YMin - a.BoundBox.YMax
        nominal = a.distToShape(b)[0]
        a.translate(App.Vector(0,args.inward,0))
        b.translate(App.Vector(0,-args.inward,0))
        volume = a.common(b).Volume
        print('nominal_mm', nominal, 'Y_remaining_mm', gap-2*args.inward,
              'shifted_distance_mm', a.distToShape(b)[0], 'intersection_mm3', volume)
        if gap <= 2*args.inward + 1e-9 or volume > 0:
            issues.append('splice clearance')
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('assembly changed during check')
        if issues:
            print('Outside manufacturing envelope:', ', '.join(issues))
            return 2
        print('Inside specified cut and splice envelope only')
        return 0
    finally:
        App.closeDocument(doc.Name)


if __name__ == '__main__':
    raise SystemExit(main())
