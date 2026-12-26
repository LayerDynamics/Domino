"""Upper TDK branch routing. Work only on a staged AC105 or descendant.
The frame is unchanged. Lengths are swept centreline lengths in mm.
"""
import json
import math
from pathlib import Path
import runpy
import FreeCAD as App
import Part

V = App.Vector
TOOLS = Path(__file__).resolve().parent
NECK = runpy.run_path(str(TOOLS/'p4-neck-feed.py'))
# Vertical tangency. Occupied right tray and rail restrict this interface to a single row.
PORTS = {'HeadFeedInputReturn': (72,62,-2), 'HeadFeedInputSupply': (72,69,-2),
         'InputLead1': (72,76,-2), 'InputLead2': (72,83,-2)}
REMOVE = ('J413Nut','J413Washer','BareEnd1','BareEnd2','LugFillet1','LugFillet2','PowerJack')


def _head(obj, controls, start):
    # Preserve the original seated board end and the validated moving-linkage path.
    # Replace only the parameter interval nearest the former rear cord entry.
    supply = obj.Name.endswith('Supply')
    t = .228 if supply else .135
    edge = NECK['bezier'](*(V(*pt) for pt in controls))
    last = edge.valueAt(t)
    entry = V(start.x,start.y,31)
    arc = NECK['bezier'](entry, entry+V(0,0,17 if supply else 16), last-edge.tangentAt(t)*(8 if supply else 12), last)
    edges = [Part.makeLine(start,entry),arc]
    count = max(3,int(edge.Length/10))
    for i in range(int(t*count),count):
        sub = edge.Curve.copy()
        sub.segment(max(i/count,t),(i+1)/count)
        edges.append(sub.toShape())
    info = {}
    shape = NECK['tube'](edges,start,V(0,0,1),info)
    obj.Shape = shape
    obj.MinimumBendRadius = info['min_radius']
    obj.RouteLength = info['length']
    obj.Label = 'FH.out to J801.2' if supply else 'J3 head return to J801.1'


def _torso(obj, start):
    # Retain the seated, clamped run up to the straight J501 approach.
    supply = obj.Name == 'InputLead1'
    y,z = (82.9,48.6) if supply else (88.53,46.)
    end = V(56,y,z)
    # Leave the 10 by 16 mm USB access gauge clear. Two tangent arcs
    # divert the jackets toward the rear once clear of the sleeves.
    radius = 9.25
    offset = 10.5 if supply else 7.5
    angle = math.acos(1 - offset/(2*radius))
    def rise(t):
        return V(0, radius*(1-math.cos(t)), radius*math.sin(t))
    a = V(start.x,start.y,11)
    b = a + rise(angle)
    c = b + rise(angle)
    first = Part.Arc(a,a+rise(angle/2),b).toShape()
    second = Part.Arc(b,c-rise(angle/2),c).toShape()
    entry = V(start.x,c.y,z-17)
    arc = NECK['bezier'](entry,entry+V(0,0,9),end+V(9,0,0),end)
    info = {}
    upper = NECK['tube']([Part.makeLine(start,a),first,second,Part.makeLine(c,entry),arc],start,V(0,0,1),info)
    retained = obj.Shape.cut(Part.makeBox(30,30,30,V(end.x,70,30)))
    tip = Part.makeCylinder((.75/3.141592653589793)**.5,6.6,V(-46.4,7 if supply else 12,65.795),V(-1,0,0))
    combined = retained.fuse(upper).fuse(tip)
    if not combined.isValid() or len(combined.Solids)!=1:
        raise ValueError(obj.Name+' disconnected')
    obj.Shape = combined
    obj.RouteLength = obj.RouteLength.Value - (62.5-end.x) + info["length"] + 6.6
    obj.Label = 'FT.out to J501.1' if supply else 'J3 torso return to J501.2'


def apply(d):
    if d.getObject('UpperDCGrommets') or not d.getObject('PowerJack'):
        raise ValueError('Expected the original rear feed')
    controls = json.loads((TOOLS/'p4-protected-paths.json').read_text())
    for name in REMOVE:
        d.removeObject(name)
    # Keep the load-bearing rear rail bracket and its fasteners. Make it solid across
    # the former diameter 8.7 aperture, preserving the 2 mm rear wall.
    cover = d.PowerJackBlock
    cover.Shape = cover.Shape.fuse(Part.makeCylinder(4.5,2,V(71,101,46),V(0,1,0))).removeSplitter()
    cover.Label = 'Stage 2 • Closed rear rail bracket'
    d.ShellRearPowerBezel.Label = 'Stage 3T • Rear rail trim'
    plate = d.BasePlateRight.Shape
    bushes = []
    for name,xyz in PORTS.items():
        o = d.getObject(name)
        start = V(*xyz)
        if name.startswith('Head'):
            _head(o,controls[name],start)
        else:
            _torso(o,start)
        def cyl(r,z,h):
            return Part.makeCylinder(r,h,V(start.x,start.y,z))
        plate = plate.cut(cyl(2.3,4,9))
        bush = cyl(2.25,5,6).fuse(cyl(3.0,5,1)).fuse(cyl(3.0,10,1)).cut(cyl(1.4,4,8)).removeSplitter()
        if name == "InputLead2":
            bush = bush.cut(Part.makeBox(8,3,2,V(68,85.4,4)))
        bushes.append(bush)
    d.BasePlateRight.Shape = plate
    o = d.addObject('Part::Feature','UpperDCGrommets')
    o.Label = 'DC feed guard sleeves • four 2.4 mm jackets'
    o.Shape = Part.makeCompound(bushes)
    d.recompute()
