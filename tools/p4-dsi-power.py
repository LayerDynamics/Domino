"""Nominal Waveshare 5-DSI-TOUCH-A kit power lead on the UNO Q JSPI1 row.

https://www.waveshare.com/img/devkit/general/MX-1.25-2PIN-2.54-3P-110MM.jpg
https://docs.arduino.cc/resources/pinouts/ABX00162-full-pinout.pdf (page 1)
The filename suggests 110 mm. Assume overall length includes both plug
envelopes. Verify wire OD, free length, strain relief, contact orientation,
polarity and spare 5V_SYS capacity with actual parts before powering.
"""
from math import sqrt
import FreeCAD as A
import Part

V = A.Vector
STOCK = 110.
PANEL_PLUG, HEADER_PLUG = 3.5, 10.
FREE = STOCK - PANEL_PLUG - HEADER_PLUG


def make(withdraw=0, *, spread=.5, protected=False, guide=True, _old_shift=False):
    """Release the display plug toward +X while leaving JSPI1 seated."""
    assert 0 <= withdraw <= 4
    # Pin tip centers from fitted UNO geometry. Socket engages 6 mm pins.
    # Vacant middle cavity passes over pin 4 (MOSI) without wiring it.
    x, y = 3.7609, 9.9568
    shell = Part.makeBox(3.5, 8, HEADER_PLUG, V(x-1.75, y-4, 207))
    for j in (-1, 0, 1):
        shell = shell.cut(Part.makeBox(1, 1, 7, V(x-.5, y+j*2.54-.5, 210.5)))
    if protected:
        # J52 is on the panel converter. Pin 1 at +Y, no connection to UNO.
        x, y = 0., -16.
        shell = Part.makeBox(3.5, 8, HEADER_PLUG, V(x-1.75, y-4, 163))
        for j in (-1, 0, 1):
            shell = shell.cut(Part.makeBox(1, 1, 7, V(x-.5, y+j*2.54-.5, 162.5)))
    plug = Part.makeBox(PANEL_PLUG, 3.2, 6, V(32+withdraw, -46, 205))
    pieces, lengths = [plug, shell], []
    for i in (-1, 1):  # JSPI1 pin 6 GND at -Y, pin 2 5V_SYS at +Y
        start = V(32+PANEL_PLUG+withdraw, -44.4, 208+i*.625)
        end = V(x, y+i*2.54, 173 if protected else 207)
        r = 6.
        a = start + V(r, r, 0)
        mid = start + V(r/sqrt(2), r-r/sqrt(2), 0)
        arc = Part.Arc(start, mid, a).toShape()
        # A moving service loop keeps both conductor lengths fixed.
        # Fan the loops apart during service. At fixed separation the wires
        # crossed near the header during the final millimetre of release.
        low, high = (-20., 90.) if protected else (-25., 60.)
        for _ in range(26):
            h = (low+high)/2
            seg = Part.BezierCurve()
            if not protected:
                seg.setPoles([a, a+V(0,35,0), V(-h,-45,196+i*(2+spread*withdraw)),
                              end+V(0,0,-37+i*5), end])
            else:
                shift = withdraw if guide else 0
                if _old_shift:
                    # Replay only. This release path hit JANALOG.4.
                    seg.setPoles([a, a+V(0,45-5*shift,0), V(10-2.5*shift,h,192+4*i),
                                  end+V(0,0,35), end])
                elif shift:
                    # Both wires move together at the display end. Keep their
                    # central span in the IOREF / 3V3 channel. Degree elevation
                    # allows local curvature control without moving J52.
                    origin = a - V(shift,0,0)
                    seg.setPoles([origin, origin+V(0,45-.75*shift,0),
                                  V(10,h,192+4*i), end+V(0,0,35), end])
                    seg.increase(11)
                    for n,dx in enumerate((1,1,-4.71,4.52,4.98,-1.14),1):
                        seg.setPole(n,seg.getPole(n)+V(dx*shift,0,0))
                else:
                    seg.setPoles([a,a+V(0,45,0),V(10,h,192+4*i),
                                  end+V(0,0,35),end])
            path = Part.Wire([arc, seg.toShape()])
            if path.Length < FREE:
                low = h
            else:
                high = h
        assert abs(path.Length-FREE) < .0001
        assert max(seg.curvature(k/200) for k in range(201)) < 1/r
        profile = Part.Wire([Part.makeCircle(.49, start, V(1,0,0))])
        wire = path.makePipeShell([profile], True, False)
        assert wire.isValid() and len(wire.Solids) == 1
        pieces.append(wire)
        lengths.append(path.Length)
    # A local distance minimum can miss penetration elsewhere on a sweep.
    crossing = sum(abs(s.Volume) for s in pieces[2].common(pieces[3]).Solids)
    if crossing >= 1e-6:
        raise ValueError(f'wire intersection mm3={crossing}')
    assert pieces[2].distToShape(pieces[3])[0] > .2
    return pieces, lengths


def install(d):
    pieces, lengths = make()
    obj = d.addObject('Part::Feature', 'DSIPower')
    obj.Label = 'DSI power | UNO Q JSPI1 2 and 6 | MX1.25 kit lead | nominal'
    obj.Shape = Part.makeCompound(pieces)
    obj.addProperty('App::PropertyFloatList','FreeWireLengths','Power').FreeWireLengths = lengths
    obj.addProperty('App::PropertyLength','NominalOverall','Power').NominalOverall = STOCK
    obj.addProperty('App::PropertyString','Pinout','Power').Pinout = (
        'JSPI1 2 red +5V, 4 vacant, 6 black GND. Verify polarity and load before power.')
    d.HeadPackaging.addObject(obj)
    return obj
