"""Rebuild the DC trunk and stationary head pair in a staged P4 document."""
from pathlib import Path
import json
import runpy

import FreeCAD as App
import Part

HERE = Path(__file__).resolve().parent
V = App.Vector
# Quintic control points. Endpoint tangents continue the straight lands.
POLES = {
    'Positive': [
        (94.0, 3.0, -25.0),
        (94.0, 3.0, -13.31442956),
        (83.88119245, -1.78426933, -3.91461324),
        (73.81786411, -12.30999794, -8.49447693),
        (73.38358545, -10.06, -16.05),
        (61.9, -10.06, -16.05),
    ],
    'Return': [
        (94.0, 11.5, -25.0),
        (94.0, 11.5, -13.80499671),
        (90.30388394, 1.91516601, -0.30676423),
        (83.54367528, -24.95429227, -6.33001778),
        (73.0424869, -21.94, -16.05),
        (61.9, -21.94, -16.05),
    ],
}


def apply(doc):
    for leg, points in POLES.items():
        y = -9.74 if leg == 'Positive' else -22.26
        splice = doc.getObject('DCSplice'+leg)
        splice.Shape = Part.makeBox(8, 11.6, 9.7, V(49.9, y-5.8, -24))
        p = [V(*xyz) for xyz in points]
        a, b = p[0]-V(0,0,3), p[-1]-V(4,0,0)
        curve = Part.BezierCurve()
        curve.setPoles(p)
        if max(curve.curvature(i/10000) for i in range(10001)) > 1/15:
            raise ValueError('trunk bend radius '+leg)
        spine = Part.Wire([Part.makeLine(a,p[0]), curve.toShape(), Part.makeLine(p[-1],b)])
        trunk = doc.getObject('DCTrunk'+leg)
        if trunk.MaxCut.Value - spine.Length <= 18 + 2*1 + .25:
            raise ValueError('insufficient cut tolerance '+leg)
        trunk.Shape = spine.makePipeShell([Part.Wire(Part.makeCircle(1.35,a,V(0,0,1)))],True,False)
        trunk.RouteLength = spine.Length
    controls = json.loads((HERE/'p4-protected-paths.json').read_text())
    lib = runpy.run_path(str(HERE/'p4-branch-upper.py'))
    for leg in ('Return','Supply'):
        name = 'HeadFeedInput'+leg
        lib['_head'](doc.getObject(name),controls[name],V(*lib['PORTS'][name]))
    doc.recompute()
