"""Stock FFMD-08-T-12.00-01-F-N ribbon envelope, seven-board head study.

Neutral assembly coordinates in mm. The two STEP ends include short stubs
but omit the flexible span. The full tolerance envelope includes those stubs.
Do not use the chosen bend radii as supplier-qualified limits.
"""

from math import cos, pi, sin, tan

import numpy as np


# Maximum CB-XX-30-7-38-025-GR ribbon section. Each connector's reference
# width in the length direction is 3.05 mm on the FFMD assembly drawing.
HALF_WIDTH = 10.3378 / 2
HALF_THICKNESS = 0.7366 / 2
FREE_LENGTH = 304.8 - 2 * 3.05
LENGTH_TOLERANCE = 3.175
STUB = 3.302
SOCKET_EXIT = (-43.976, -25.5, 205.3358)
PLUG_EXIT = (9.9035, -4.0213, 238.1195)
SPANS = (0, 1, 41, 42, 82, 83, 123, 124, 164, 165, 205, 206, 246, 247, 287, 288)


def make(length=FREE_LENGTH):
    """Return (center, width vector, thickness vector) at each loft station."""
    if not np.isfinite(length) or abs(length - FREE_LENGTH) > LENGTH_TOLERANCE + 1e-9:
        raise ValueError("Length outside stock FFMD assembly tolerance")
    x, y, z = np.eye(3)
    position = np.array(SOCKET_EXIT)
    dest = np.array(PLUG_EXIT)
    sections = [(position, y, z)]
    used = 0.0

    def line(distance, direction, width, normal):
        nonlocal position, used
        if distance <= 0:
            raise ValueError("Ribbon span collapsed")
        position = position + distance * direction
        sections.append((position, width, normal))
        used += distance

    def bend(radius, axis, forward, up, skew=0.0, angle=pi):
        # Oblique generators cut the flat strip at width / cos(skew).
        nonlocal position, used
        for u in np.linspace(0, angle, 41)[1:]:
            offset = u * tan(skew) * axis + sin(u) * forward + (1 - cos(u)) * up
            normal = cos(u) * up - sin(u) * forward
            sections.append((position + radius * offset, axis / cos(skew), normal))
        position = sections[-1][0]
        used += radius * angle / cos(skew)

    skew = 0.183
    lead = 4.35
    first_radius = 2.6
    return_radius = 3.05
    loop_radius = 3.7
    final_radius = 1.4
    tail = 3.4
    if min(lead - HALF_WIDTH * tan(skew), tail) < STUB:
        raise ValueError("Bend intrudes into an FFMD STEP stub")

    axis = sin(skew) * x + cos(skew) * y
    forward = cos(skew) * x - sin(skew) * y
    width = axis / cos(skew)
    line(lead, x, width, z)
    # Preserve the 17.3 mm rise while moving the first upright clear of ADC73.
    upright = 17.3 - 2 * first_radius
    drift = (pi * (first_radius + return_radius) + upright) * sin(skew)
    cross = (dest[1] - position[1] - drift) / sin(2 * skew)
    bend(first_radius, axis, forward, z, skew, pi / 2)
    line(upright / cos(skew), cos(skew) * z + sin(skew) * axis, width, -forward)
    bend(first_radius, axis, z, -forward, skew, pi / 2)
    line(cross, 2 * sin(skew) * axis - x, width, -z)
    bend(return_radius, axis, -forward, z, skew)

    # The paired, opposing runs take up the stock length variation equally.
    line(-12.0 - position[0], x, y, z)
    bend(loop_radius, y, x, z)
    drop = position[2] + 2 * loop_radius - dest[2]
    remaining = dest[0] - position[0] + drop + final_radius * (pi - 4) + pi * loop_radius
    line((length - used - remaining) / 2, -x, y, -z)
    bend(loop_radius, y, -x, z)
    line(dest[0] - position[0] - 2 * final_radius - tail, x, y, z)
    bend(final_radius, y, x, -z, angle=pi / 2)
    line(drop - 2 * final_radius, -z, y, -x)
    bend(final_radius, y, -z, x, angle=pi / 2)
    line(tail, x, y, z)
    if abs(used - length) > 1e-7 or np.linalg.norm(position - dest) > 1e-7:
        raise ValueError("FFMD length or endpoint mismatch")
    return np.array(sections)


def envelope(length=FREE_LENGTH):
    """Build the maximum-section ruled loft compound in headless FreeCAD."""
    import FreeCAD as App
    import Part

    wires = []
    for center, width, normal in make(length):
        vertices = [
            App.Vector(*(center + i * HALF_WIDTH * width + j * HALF_THICKNESS * normal))
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        wires.append(Part.makePolygon(vertices + vertices[:1]))
    spans = [
        Part.makeLoft(wires[i:j + 1], True, True)
        for i, j in zip(SPANS, SPANS[1:])
    ]
    if any(len(s.Solids) != 1 or not s.isValid() for s in spans):
        raise ValueError("Invalid FFMD loft")
    return Part.makeCompound(spans)
