# Domino P4 | Required five-bar neck

**Earlier revision.** Use the [current P4 print and service guide](30-print.md) for springs, bearing retention, mounting and load estimates.

The owner's Option B decision supersedes the belt proposal and P3 elbow motors. Preserve P3 for comparison. Open mechanical/domino-p4-drives.FCStd for the exposed mechanism and mechanical/domino-p4.FCStd for installed geometry.

![Exposed P4](domino-p4-drives.png)

## Mechanical path

The pan fixes the two transverse drive axes at Y ±24, Z 26 mm. Each horn drives a 34 mm crank. Each passive elbow carries a 60 mm link ending on the same 6 mm cross pin. In side projection the frame closes the fifth side. Fixing the two crank angles locates the wrist at the intersection of two 60 mm circles on the selected assembly branch. The separated link planes introduce bending in the cross pin. The rear pair of parallelograms carries a 12 mm vertical reference to prevent free tipping. The third motor turns the head around Z. This assigns yaw provisionally. Independent pitch and roll remain open.

| Static configuration | Wrist Y,Z mm | Yaw | Roof mm | Absolute sine between upper links |
|---|---|---|---|---|
| Upright | 0,100 | 0° | 250 | .996 |
| Sleep | 0,48 | 0° | 198 | .538 |
| Look | −20,80 | 12° | 230 | .957 |

The folded position has less margin to upper-link alignment. For a centered vertical load F at the wrist and ideal massless links, each upper link carries F × 60 / (2 × vertical rise from elbow). This gives 0.68 F upright and 1.79 F folded. Taking moments about each crank axis gives approximately 22 and 26 N mm per newton respectively. Excludes carrier moments, linkage weight, friction, impacts and acceleration. No measured efficiency or actuator qualification.

## Reproduction and limits

The original assembly generator required the retired P3 housing. Use the [current P4 workflow](p4-workflow.md) for the saved assembly.

Static solids only. Drive pair checks and drive-to-housing checks use 0.001 cubic mm overlap threshold with bounding box screening. No continuous path, tolerance stack, cable routing, retention or strength approval. See [P4 joint design](28-p4-joints.md) for the revised hardware and outstanding physical checks. See [load assessment](29-p4-loads.md) for the revised springs and static load cases. Physical qualification remains open. Preserve independent orientation requirements in subsequent revisions.
