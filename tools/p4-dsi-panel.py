"""Waveshare 5-DSI-TOUCH-A nominal fit model, dimensions in mm.
https://files.waveshare.com/wiki/5-DSI-TOUCH-A/050-dsi-touch-a-PDF-20250422.pdf

Rear drawing right is -X and up +Z. The flat face is at Y=-54.
Outer envelope, visible area, 7.8 rear plate extent, 5 high mounting
pillars and hole pattern follow the drawing. The 4.3 OD pillars, 3.5 blind
depth, rear plate contours, connector envelopes and launch direction are
estimates. Require a part check before release. No cable included.
"""
import FreeCAD as App
import Part


def panel():
    V = App.Vector
    Y = V(0, 1, 0)

    def slab(x, y, z, w, t, h, r=0):
        block = Part.makeBox(w, t, h, V(-x-w, y, z))
        if r:
            block = block.makeFillet(r, [e for e in block.Edges if e.BoundBox.YLength > t - .001])
        return block

    # Split the front surface without removing glass or changing its thickness.
    front = slab(-64.5, -54, 160.6, 129, 5.6, 72.8, 4)
    visible = slab(-55.16, -54, 165.86, 110.32, .5, 62.28)
    front = front.cut(visible).fuse(visible)
    rear = slab(-35, -48.4, 172, 63, 2.2, 50, 4)
    rear = rear.fuse(slab(24.5, -48.4, 168, 33.5, 2.2, 58, 4))
    for z in (172.5, 221.5):
        rear = rear.cut(Part.makeCylinder(5.5, 3, V(-19, -48.5, z), Y))
    rear = rear.fuse(slab(-37, -48.4, 179.5, 12, 2.2, 35, 2))
    rear = rear.removeSplitter()
    # Scaled connector envelopes. FFC centerline at (32,-44.95,190).
    rear = rear.fuse(slab(-32, -46.2, 181.75, 5.5, 2.5, 16.5))
    rear = rear.fuse(slab(-32, -46.2, 204, 5.5, 2.5, 8))
    # Nominal 3 mm inserted tail and 0.34 mm slot with contact face toward +Y.
    rear = rear.cut(slab(-32.1, -45.14, 184, 3.3, .34, 12))
    assembly = front.fuse(rear)
    for xs, offset in (((-58.5, 58.5), 30.5), ((-39, 19), 24.5)):
        for x in xs:
            for z in (197-offset, 197+offset):
                boss = Part.makeCylinder(2.15, 5, V(-x, -48.4, z), Y)
                bore = Part.makeCylinder(1.25, 3.6, V(-x, -46.9, z), Y)
                assembly = assembly.fuse(boss.cut(bore))
    assert assembly.isValid() and len(assembly.Solids) == 1
    return assembly
