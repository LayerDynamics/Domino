"""Terminal datums in assembly millimetres. Rebuild only in a staged document."""
import FreeCAD as App
import Part
import runpy
from pathlib import Path

V = App.Vector


def terminals(i, leg):
    yield 'Motor51', (
        ('MotorInput'+leg, (-35.5+2.54*i,-38.65,20.645), (0,1,0)),
        ('MotorOutput'+leg, (-8.85+2.54*i,-38.65,20.645), (0,1,0)),
        ('LinkMotor'+str(i), (-33-2.54*i,-9.35,20.645), (0,-1,0)))
    yield 'Startup51', (
        ('Head12'+leg+'Base', (-38.7,55.73+2.54*i,25.645), (-1,0,0)),
        ('StartupInput'+leg, (-38.7,43.73+2.54*i,25.645), (-1,0,0)),
        (('VinReturn','VinLead')[i], (-70.3,46.27-2.54*i,25.645), (1,0,0)),
        ('HeadFeedInput'+leg, (-70.3,58.27-2.54*i,25.645), (1,0,0)))


def branches(i, leg):
    yield 'HeadAudio'+leg,'HeadBoard',(-40.4,39.355,199+2.54*i),(-1,0,0),2.90
    yield 'HeadPanel'+leg,'Panel51',(-6.50-2.54*i,1.8,163.51),(0,-1,0),2.90
    yield 'DistributionLead'+leg,'PowerBoard',(-46.4,24-5*i,65.795),(-1,0,0),6.6
    yield 'MotorOutput'+leg,'TorsoBoard',(62+5*i,8.4,23.795),(0,1,0),6.6
    yield 'LinkMotor'+str(i),'RoboticsCarrier',(74.6,-4+5.08*i,65.795),(-1,0,0),6.6


def contacts(d, install=False):
    for i,leg in enumerate(('Return','Supply')):
        for board, rows in terminals(i,leg):
            entry=d.getObject(board+'Entry')
            solids=entry.Shape.Solids
            assert len(solids)==4*len(rows)
            for j,(wire,p,u) in enumerate(rows):
                k=4*j+2*i
                if install:
                    solids[k]=Part.makeCylinder(.70,2.90,V(*p),V(*u))
                tip,jacket=solids[k:k+2]
                assert (tip.CenterOfMass-V(*p)-V(*u)*1.45).Length<1e-6,wire
                for a,b in [(tip,d.getObject(board).Shape),(tip,jacket),(jacket,d.getObject(wire).Shape)]:
                    gap=a.distToShape(b)[0]
                    assert gap<1e-5 and abs(a.common(b).Volume)<1e-6,(wire,gap)
            if install:
                entry.Shape=Part.makeCompound(solids)
                entry.Label=board+' installed terminal conductors'
        for name,board,p,u,length in branches(i,leg):
            o=d.getObject(name)
            tip=Part.makeCylinder((.75/3.141592653589793)**.5,length,V(*p),V(*u))
            if install and abs(o.Shape.common(tip).Volume)<1e-6:
                o.Shape=o.Shape.fuse(tip)
                o.RouteLength=o.RouteLength.Value+length
            assert len(o.Shape.Solids)==1 and abs(o.Shape.common(tip).Volume-tip.Volume)<1e-5,name
            contact=d.getObject(board).Shape
            gap=tip.distToShape(contact)[0]
            assert gap<1e-5 and abs(tip.common(contact).Volume)<1e-6,(name,gap,tip.common(contact).Volume)
    print('PASS 24 terminal engagements',flush=True)


def verify(d):
    contacts(d)
    runpy.run_path(str(Path(__file__).with_name('p4-panel-guide.py')))['_check_key'](d)


def rebuild(d):
    """Re-sweep downstream paths into an isolated copy of the seated assembly."""
    import json
    paths = json.loads(Path(__file__).with_name('p4-protected-paths.json').read_text())
    lib = runpy.run_path(str(Path(__file__).with_name('p4-neck-feed.py')))
    if len(paths) != 20:
        raise ValueError('Incomplete static harness definition')
    for name, controls in paths.items():
        if name.startswith(('MotorInput','HeadFeedInput')):
            # Dedicated split feeds use separate curves. Never reconnect to J502.
            if not d.getObject('BranchHolderMotor') or not d.getObject('BranchHolderHead'):
                raise ValueError('Missing independent supply harness')
            continue
        obj = d.getObject(name)
        pts = [V(*xyz) for xyz in controls]
        curve = lib['bezier'](*pts)
        edges = []
        count = max(3, int(curve.Length / 10))
        for j in range(count):
            sub = curve.Curve.copy()
            sub.segment(j / count, (j+1) / count)
            edges.append(sub.toShape())
        data = {}
        shape = lib['tube'](edges, pts[0], pts[1]-pts[0], data)
        if abs(shape.Volume / (4.523893 * data['length']) - 1) >= .001 or data['min_radius'] < 9:
            raise ValueError(name)
        obj.Shape = shape
        obj.RouteLength = data['length']
        obj.MinimumBendRadius = data['min_radius']
    contacts(d, True)
    d.recompute()
    verify(d)
