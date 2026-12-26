"""J52 captive guide for the Panel51 mounted at (-16, 2, 158.865).

The unmodified 1x3 housing is symmetrical. Fit the empty through-shroud
over J52 and bond its foot to the board before connecting power. Verify
the supplied cable's polarity by continuity, seat +5 V at +Y and bond
the key to that housing through the +Y slot, with the flange outside.
The slot limits lift to 6.6 mm. Service the display at its MX1.25 end.
Dimensions in mm are nominal and must be checked on the actual harness.
"""
import FreeCAD as App
import Part

__all__ = ['install']
_V = App.Vector


def _box(x, y, z, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, _V(x, y, z))


def _parts():
    # 0.25 per face for the kit's nominal 3.5 x 8 plug. The right wall
    # ends at X=2.65 to clear the converter board edge at X=2.83.
    sleeve = _box(-2.75, -21.1, 160.46, 5.40, 10.2, 12.54)
    bore = _box(-2., -20.25, 160., 4., 8.50, 14.)
    window = _box(-1.45, -12., 162.95, 2.90, 2., 9.05)
    # Leave 0.35 lateral and 0.49 vertical clearance to the adjacent passive.
    relief = _box(-3., -12., 160., .85, 2., 1.4)
    guide = sleeve.cut(bore).cut(window).cut(relief)
    # Bond film included in the installed solid, separated for printing.
    foot = _box(-2.75, -21.1, 160.375, 5.4, 10.2, .085).cut(bore).cut(relief)
    tab = _box(-1.2, -11.9, 163.2, 2.4, 1.25, 2.2)
    flange = _box(-1.9, -10.65, 163.2, 3.8, .8, 2.2)
    key = tab.fuse(flange).removeSplitter()
    film = _box(-1.2, -12., 163.2, 2.4, .1, 2.2)
    return (guide, foot), (key, film)


def install(d):
    """Fit the two bonded components to the selected populated assembly."""
    if len(d.Panel51.Shape.Solids) != 41 or len(d.DSIPower.Shape.Solids) != 4:
        raise ValueError('J52 requires the populated Panel51 and the supplied cable')
    names = ('PanelGuide', 'PanelPlugKey')
    components = _parts()
    for name, (body, adhesive), target in zip(names, components, (d.Panel51, d.DSIPower)):
        shape = body.fuse(adhesive).removeSplitter()
        if len(shape.Solids) != 1 or not shape.isValid():
            raise ValueError('Invalid component '+name)
        if shape.distToShape(target.Shape)[0] > 1e-5:
            raise ValueError('Missing bond contact '+name)
        for obstacle in (d.Panel51.Shape, d.DSIPower.Shape):
            if sum(abs(s.Volume) for s in shape.common(obstacle).Solids) > 1e-6:
                raise ValueError('Interference at '+name)
        part = d.getObject(name)
        if part is None:
            part = d.addObject('Part::Feature', name)
            d.HeadPackaging.addObject(part)
        part.Label = 'J52 captive shroud + bond' if name == names[0] else 'J52 +5 V plug key + bond'
        part.Shape = shape
    d.recompute()
    _check_key(d)


def _check_key(d):
    # The keyed plug must hit the guide while its face is still 0.5 mm
    # above the pin tips. A second check proves the upper stop is present.
    shell = d.DSIPower.Shape.Solids[1]
    key = d.PanelPlugKey.Shape
    guide = d.PanelGuide.Shape
    pair = Part.makeCompound([shell, key])
    cases = ((0, 180, 6.5), (0, 90, 6.5), (0, 270, 6.5),
             (-2.54, 0, 6.5), (2.54, 0, 6.5), (0, 0, 6.9))
    for shift, angle, lift in cases:
        sample = pair.copy()
        sample.rotate(_V(0, -16, 0), _V(0, 0, 1), angle)
        sample.translate(_V(0, shift, lift))
        if sum(abs(s.Volume) for s in guide.common(sample).Solids) < .05:
            raise ValueError(('Unblocked J52 insertion or lift', shift, angle, lift))
    for i in range(67):
        sample = pair.copy()
        sample.translate(_V(0, 0, i / 10.))
        if sum(abs(s.Volume) for s in guide.common(sample).Solids) > 1e-6:
            raise ValueError(('J52 guide obstructs lift', i / 10.))
