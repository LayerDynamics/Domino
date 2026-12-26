"""HF01 single captive 12 V entry. The installed model ends at the cord datum.

Supersedes the J413 barrel jack and solder lugs. Preserve object names for
stable references in the P4 assembly. See Power/HeadFeed for external harness.
"""
import FreeCAD as App
import Part

V = App.Vector
HEAD_POS = V(73, 85, 48)
HEAD_RET = V(69, 85, 48)
TRIM_X = 62.5


def _boot():
    # Custom potted fan-out. Two head tails exit toward -Y. The left bank
    # takes the original pair to J501. No conductors are joined in this boot.
    body = Part.makeBox(11, 14, 10, V(65.5, 85, 41))
    body = body.makeFillet(.75, [e for e in body.Edges if e.BoundBox.YLength > 13])
    elbow = Part.makeBox(2, 5, 3.6, V(65.5, 81.1, 46.8))
    body = body.fuse(elbow)
    # Flange captured by the original 2 mm panel and external ferrule.
    # Machined sleeve dimensions are allowances, not M8 threaded features.
    flange = Part.makeCylinder(5.4, 2, V(71, 99, 46), V(0, 1, 0))
    sleeve = Part.makeCylinder(4.1, 4.5, V(71, 101, 46), V(0, 1, 0))
    jacket = Part.makeCylinder(3.6, 1.2, V(71, 105.5, 46), V(0, 1, 0))
    return body.fuse(flange).fuse(sleeve).fuse(jacket).removeSplitter()


def install(d):
    """Install on the reopened, complete P4 before the neck pair is fitted."""
    if 'HF01' in d.PowerJack.Label:
        raise ValueError('HF01 already installed')
    def fit(name, shape, label):
        assert shape.isValid() and len(shape.Solids) == 1, name
        obj = d.getObject(name)
        obj.Shape = shape
        obj.Label = label

    fit('PowerJack', _boot(), 'HF01 • four-core 12 V cord entry and isolated fan-out')
    for name, label in (('J413Washer', 'bearing washer'), ('J413Nut', 'swaged retaining collar')):
        item = d.getObject(name)
        # Keep outer profiles. The close-fit bore captures the sleeve.
        sleeve = Part.makeCylinder(4.2, item.Shape.BoundBox.YLength,
                                   V(71, item.Shape.BoundBox.YMin, 46), V(0, 1, 0))
        bore = Part.makeCylinder(4.1, 5, V(71, 102, 46), V(0, 1, 0))
        fit(name, item.Shape.fuse(sleeve).cut(bore).removeSplitter(), 'HF01 • ' + label)

    for i, y, z, label in [('1', 82.9, 48.6, '12 V positive'), ('2', 88.53, 46, 'return')]:
        wire = d.getObject('InputLead' + i)
        tip = V(TRIM_X, y, z)
        # Preserve the original inboard route up to the straight section.
        # Section area and length are exact for the round swept jacket.
        short = wire.Shape.cut(Part.makeBox(30, 30, 50, V(TRIM_X, 75, 10)))
        assert abs(short.BoundBox.XMax - TRIM_X) < .001
        fit(wire.Name, short, f'HF01 to J501.{i} • {label}')
        wire.RouteLength = short.Volume / (3.141592653589793 * 1.2**2)
        tail = Part.makeCylinder(1.2, 3, tip, V(1, 0, 0))
        cuff = Part.makeCone(1.35, 1.65, 2, tip + V(1, 0, 0), V(1, 0, 0)).cut(tail)
        fit('BareEnd'+i, tail, 'HF01 • insulated boot tail ' + label)
        fit('LugFillet'+i, cuff, 'HF01 • tail strain cuff ' + label)
    d.recompute()
    for a, b in [('PowerJackBlock', 'PowerJack'), ('J413Washer', 'PowerJackBlock'),
                 ('J413Washer', 'J413Nut'), ('J413Nut', 'PowerJack')] + [
                     pair for i in ('1', '2') for pair in (
                         ('InputLead'+i, 'BareEnd'+i), ('BareEnd'+i, 'LugFillet'+i),
                         ('BareEnd'+i, 'PowerJack'), ('LugFillet'+i, 'PowerJack'))]:
        sa, sb = d.getObject(a).Shape, d.getObject(b).Shape
        assert sa.distToShape(sb)[0] < 1e-5 and abs(sa.common(sb).Volume) < 1e-6, (a, b)
    return d.PowerJack
