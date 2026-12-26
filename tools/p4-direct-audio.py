"""Standalone MCHStreamer Lite USB fallback for the DSI head.

Nominal cable and overmold clearances only. The modeled cut length is between
jacket exits. Supplier plug geometry, host power and audio still need testing.
"""
import FreeCAD as App
import Part

V = App.Vector
_LENGTH = 130.0
_RADIUS = 2.5  # Reserve the larger of the former 3 and 5 mm OD leads throughout.
_OLD = ('HeadHubMount', 'HeadHubEnvelope', 'HubHostLead', 'HubHostBoot')


def _lead(shift):
    """Hold length fixed as the host plug withdraws toward the right service port."""
    if not 0 <= shift <= 8:
        raise ValueError('USB-C boot travel outside the 0 to 8 mm service stroke')
    curve = Part.BezierCurve()
    # The loop unfurls beneath the UNO. Both exit tangents remain fixed.
    lo, hi = 147., 220.
    for _ in range(26):
        z = (lo + hi) / 2
        curve.setPoles([V(-19, 4, 211.5), V(1, 4, 211.5), V(10, -16, 208),
                        V(38, 30, z), V(58 + shift, 23, 172),
                        V(85 + shift, 19.86, 191), V(85 + shift, 19.86, 212.5)])
        edge = curve.toShape()
        if edge.Length > _LENGTH:
            lo = z
        else:
            hi = z
    bend = 1 / max(curve.curvature(i / 1000) for i in range(1001))
    if abs(edge.Length - _LENGTH) > .001 or bend < 20:
        raise ValueError((shift, edge.Length, bend))
    section = Part.Wire([Part.makeCircle(_RADIUS, curve.value(0), V(1, 0, 0))])
    lead = Part.Wire([edge]).makePipeShell([section], True, False)
    if not lead.isValid() or len(lead.Solids) != 1:
        raise ValueError('Invalid direct USB jacket')
    return lead, edge.Length, bend


def withdrawal(shift):
    """Return the cable solid for a host boot displacement in millimetres."""
    return _lead(shift)[0]


def install(d):
    """Convert an isolated DSI assembly, leaving save and promotion to its owner."""
    if not d.getObject('DSIRibbon') or not d.getObject('MCHStreamerLiteEnvelope'):
        raise ValueError('Direct audio requires the DSI head with MCHStreamer Lite')
    groups = d.HeadPackaging
    wire = d.HeadAudioUSBLead
    lead, length, bend = _lead(0)
    body = Part.makeBox(19, 12, 10, V(70.50, 13.86, 212.5))
    for a, b in ((d.MCHStreamerLiteEnvelope.Shape, lead), (lead, body),
                 (body, d.UNO.Shape)):
        if a.distToShape(b)[0] > .0001 or sum(abs(s.Volume) for s in a.common(b).Solids) > 1e-6:
            raise ValueError('Direct USB end gap or interference')
    boot = d.getObject('DirectAudioBoot')
    if boot is None:
        boot = d.addObject('Part::Feature', 'DirectAudioBoot')
        groups.addObject(boot)
    boot.Label = 'UNO Q USB-C direct audio boot | nominal'
    boot.Shape = body
    wire.Shape = lead
    wire.Label = 'MCHStreamer Lite to UNO Q USB-C | 5 mm OD nominal'
    for key, value in (('RouteLength', length), ('MinimumBendRadius', bend),
                       ('JacketDiameter', 2 * _RADIUS)):
        if key not in wire.PropertiesList:
            wire.addProperty('App::PropertyLength', key, 'Harness')
        setattr(wire, key, value)
    for name in _OLD:
        if d.getObject(name):
            d.removeObject(name)
    groups.Label = 'Head packaging | direct USB audio and DSI'
    d.recompute()
