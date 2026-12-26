"""Fixed JMISC cable guide and removable top cap in the neutral head frame.

See docs/engineering/jmisc-holder.md for fit checks before use. Dimensions
are in mm. The actual FFMD-08-T and the printed fit remain unqualified.
"""
import FreeCAD as App
import Part


def _box(x0, y0, z0, x1, y1, z1):
    # XY origin is the J9 pin 43–58 group centre. Z is assembly height.
    origin = App.Vector(11.4275 + x0, -4.0213 + y0, z0)
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, origin)


def _join(parts):
    return parts[0].fuse(parts[1:]).removeSplitter()


def make_parts(stock_tray):
    """Cut the one-sided outlet and build a cap that seats on the tray."""
    # The guide remains in place during insertion. The raised +X wall
    # obstructs a reversed ribbon before the nominal pin entry height.
    tray_fill = _box(-3.90, -9.80, 235.50, 3.95, 32.70, 241)
    wall = _box(1.895, -7.65, 239.50, 3.295, 5.45, 243.55)
    blank = _join([stock_tray, tray_fill, wall])
    pocket = _box(-1.645, -7.45, 233, 1.895, 7.45, 246)
    outlet = _box(-7.10, -5.63, 237.05, -1.40, 5.63, 246)
    tray = blank.cut(_join([pocket, outlet])).removeSplitter()

    # Both flanges bear on the tray at Z241, clear of the ribbon exit.
    # The bonnet limits upward travel. No retainer enters the mating gap.
    stop = _box(-1.30, -7.09, 239.70, 1.50, 7.09, 242.60)
    flanges = [_box(-3.10, a, 241, 1.50, b, 242.60)
               for a, b in [(-9.32, -5.99), (5.99, 9.32)]]
    bonnet_stop = _box(-1.28, -5.00, 242.10, 1.48, 5.00, 246.55)
    cap = _join([stop, *flanges, bonnet_stop])
    if any(not s.isValid() or len(s.Solids) != 1 for s in (tray, cap)):
        raise ValueError("Invalid JMISC holder or tray")
    if cap.common(tray).Volume > 1e-6:
        raise ValueError("JMISC holder intersects its tray")
    return tray, cap


def install(d):
    """Install after placing BoardTray and cutting its roof bolt holes."""
    if d.getObject("JMISCHolder"):
        raise ValueError("JMISC holder already installed")

    tray, cap = make_parts(d.BoardTray.Shape)
    holder = d.addObject("Part::Feature", "JMISCHolder")
    d.HeadCompute.addObject(holder)
    holder.Shape = cap
    d.BoardTray.Shape = tray
    return holder
