"""Continuous head power pair, split at tangent points for P4 rigid and flex checks.

Conductor centreline dimensions in mm, 0.75 mm² stranded with nominal 2.4 mm insulation OD.
The 9 mm rolling bend is a packaging requirement for cable selection. The
predicted travel still needs verification with a terminated high-flex sample.
"""
import math

import FreeCAD as A
import Part

V = A.Vector
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
R = 1.2
NAMES = ('Head12Return', 'Head12Supply')
BACK, FRONT = 57.8, 39.8
BEND = (BACK - FRONT) / 2
START, END, UPRIGHT = 63., 151., 56.


def bezier(*poles):
    curve = Part.BezierCurve()
    curve.setPoles(list(poles))
    return curve.toShape()


def tube(edges, start, direction, info):
    path = Part.Wire(edges)
    radius = min(1 / c for edge in edges for j in range(101)
                 if (c := edge.curvatureAt(edge.FirstParameter +
                     (edge.LastParameter - edge.FirstParameter) * j / 100)) > 1e-6)
    assert radius >= BEND - 1e-6, radius
    section = Part.Wire([Part.makeCircle(R, start, direction)])
    jacket = path.makePipeShell([section], True, False)
    assert jacket.isValid() and len(jacket.Solids) == 1
    info.update(length=path.Length, radius=R, spine=path, anchor=start, min_radius=radius)
    return jacket


def route(i):
    x = 20 + 3.5 * i
    return V(x, BACK, START), V(x, FRONT, END)


def fixed(i, info):
    # The positive leg takes the more forward lane over the yaw motor cable.
    a = V(69 + 4*i, 85, 48)
    p, _ = route(i)
    radius = 37 - p.x
    b = V(37, BACK, START + radius)
    m = b - X * (radius / math.sqrt(2)) - Z * (radius - radius / math.sqrt(2))
    return tube([bezier(a, a-Y*16, V(63+5*i, BACK-10*i, 60),
                        V(62+5*i, BACK-9*i, b.z), b+X*16, b),
                 Part.Arc(b, m, p).toShape()], a, -Y, info)


# 282834-2 rear-entry clamp faces, return then supply. The jacket ends
# at the mouth. Stripped wire and internal contact pressure need sample checks.
J5_PATHS = [[[20.0, 39.8, 151.0],
  [20.0, 39.8, 160.01739876605623],
  [19.62748088857589, 47.342231532740314, 175.67318379519844],
  [33.98775902913543, 32.298926691145915, 179.81195533052397],
  [36.879949258062126, 33.30401019076147, 171.68553645831332],
  [36.43, 27.907208059640848, 166.65],
  [36.43, 21.7, 166.65]],
 [[23.5, 39.8, 151.0],
  [23.5, 39.8, 158.97906231354406],
  [21.4222059818664, 46.28574973086705, 175.0004187164147],
  [31.616990119419935, 28.049158305153714, 173.09183263181168],
  [34.283160074511684, 31.196045770509507, 171.50462446406615],
  [33.89, 27.78860091902705, 166.65],
  [33.89, 21.7, 166.65]]]


def head(i, info):
    poles = [V(*v) for v in J5_PATHS[i]]
    assert (route(i)[1]-poles[0]).Length < 1e-6
    return tube([bezier(*poles)], poles[0], Z, info)


def cable(name, placement, info):
    """Roll the U in the existing media slot at constant free length."""
    p, rest = route(NAMES.index(name))
    tip = placement.multVec(rest)

    def rise(t):
        v = V(p.x, FRONT, t)
        h = (tip.z-t)*.4
        return bezier(v, v+Z*h, tip-Z*h, tip)

    target = START + END - 2*UPRIGHT + math.pi*BEND
    t = UPRIGHT
    for _ in range(12):
        t += (START-t + math.pi*BEND + rise(t).Length - target)/2
    assert t < START - 1 and t - BEND - R > 10, t
    arc = Part.Arc(V(p.x, BACK, t), V(p.x, FRONT+BEND, t-BEND), V(p.x, FRONT, t))
    jacket = tube([Part.makeLine(p, V(p.x, BACK, t)), arc.toShape(), rise(t)], p, -Z, info)
    assert abs(info['length'] - target) < .001
    info.update(tip=tip, roll=t)
    return jacket


def install(d):
    for name in NAMES:
        assert not any(d.getObject(name+s) for s in ('Base', '', 'Tail'))
    group = d.addObject('App::DocumentObjectGroup', 'HeadSupplyHarness')
    for i, name in enumerate(NAMES):
        data = [{}, {}, {}]
        shapes = (fixed(i, data[0]), cable(name, A.Placement(), data[1]), head(i, data[2]))
        for a, b in zip((d.PowerJack.Shape, *shapes), (*shapes, d.HeadHubEnvelope.Shape)):
            assert a.distToShape(b)[0] < 1e-5, name
            assert sum(abs(s.Volume) for s in a.common(b).Solids) < 1e-6, name
        for ext, shape, info in zip(('Base', '', 'Tail'), shapes, data):
            part = d.addObject('Part::Feature', name+ext)
            part.Label = ('J5.1 return' if i == 0 else 'J5.2 +12 V') + ' / ' + (ext or 'Rolling loop')
            part.Shape = shape
            part.addProperty('App::PropertyLength', 'RouteLength', 'Harness')
            part.RouteLength = info['length']
            part.addProperty('App::PropertyLength', 'MinimumBendRadius', 'Harness')
            part.MinimumBendRadius = info['min_radius']
            group.addObject(part)
    d.recompute()
