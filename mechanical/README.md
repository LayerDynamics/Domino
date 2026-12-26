# Domino P4 geometry

Open [domino-p4-electronics.FCStd](domino-p4-electronics.FCStd) in FreeCAD. Check the [installed board inventory](../docs/engineering/p4-board-inventory.md) before comparing revisions. Power and harness qualification remain open. Keep the assembly unpowered. Generate a fresh neutral STEP from the saved revision when needed.

[Part exports](p4-print-stages/) contains 44 matching STEP and STL pairs in print orientation. The [J52 guide and plug key](p4-panel-guide/) have two additional pairs. Match each STL with its corresponding STEP. The center base plate includes the Motor51 clearance relief. This geometry is for review pending hardware qualification.

## Grounded supply installation

The [UHP wiring schedule](../electronics/DominoP4/Power/HeadFeed/source.csv) maps the lower rear C14 and DC trunks by FreeCAD name. The nominal C14 flange center is (−35, 103, −35) mm. Its 28 × 20 mm opening and flush fasteners are in the torso band. The old upper opening is closed. The center plate has no upper-feed through holes. Use the current center plate, rear panel, torso band and inlet hood together.

The body and terminals are drawing-based envelopes. The screw, splice, crimp, insulation and mounting details are fit studies. MainsBond denotes mechanical mounting feet only. ACBranchWire2 represents the direct protective-earth path. Confirm every terminal against the molded markings before any fabrication. The printed hood has no insulation or fire rating. AC protection, conductor retention, dielectric separation, bonding and thermal tests remain open. See [electrical limits](../electronics/DominoP4/Power/HeadFeed/README.md).

## Collision coverage

Run `python3 -B tools/p4.py run integrated` from the project root. The [installed feature list](../tools/p4-installed-features.txt) records the required geometry by internal FreeCAD name. Update it when installing or retiring parts. Keep superseded geometry outside the checkout. The [collector](../tools/p4-geometry.py) includes hidden shapes and additions, rejects missing names and null shapes, and skips organizational groups to avoid counting their children twice.

The static check uses the installed inventory. Motion splits the three motor output hubs from their cases to rotate independently. The static check covers pairs that move as a rigid unit. Both checks report intersections above 0.001 mm³.

Run `python3 -B tests/p4_hidden_collision.py` with FreeCAD installed to exercise both checks on a private copy. It hides a junction after moving it into another part, reopens the copy, and requires both checkers to detect the measured 32 mm³ intersection.

## What belongs here

- Keep the native assembly at this level. Keep generated intermediates and alternate pose exports outside the checkout.
- The Vision J1 document in `inputs/` remains a reference input for sensor and camera checks. It is not the installed display.
- `stock/` contains purchased-part geometry and other reference data. Board package models stay with their KiCad projects.
- Earlier build notes describe intermediate assemblies. Historical macros that open those stages require the corresponding archived inputs. Do not mix those exports with this set.

## Verification

Run `python3 -B tools/p4.py run integrated --only prints --force` from the repository root to compare the exported pairs with the saved assembly. A mismatch in the working model fails the check. Isolated design trials may stage candidate replacements.

The [seated connector study](p4-electronics/README.md) uses nominal contact profiles. The panel converter, some connector mates and the controller modules still use fit envelopes. Mechanical fit does not establish wiring, startup or fault protection. See the [power qualification record](../electronics/DominoP4/Power/Power54.md).
