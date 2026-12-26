# Domino P2 mechanical integration

Historical design study. The prototype generators and intermediate assemblies have been retired. See the [P4 assembly](../../mechanical/README.md) for the maintained model.

![Inside the body, viewed from behind with the shell and head hidden](domino-p2-lift.png)

## P2.1 shoulder access

The two -access.FCStd files include an editable ServiceChassis cut. The STEP files and original P2 documents are the pre-relief revision. Rebuild the updated document from either FreeCAD base using the following command with a fresh output path.

The arm ends at X79. The original right opening ends at X78. A local pocket to X80.5 across Y9.5–18.5 provides 1.5 mm nominal lateral clearance. A static gauge spanning X26–80 and Y10–18 clears the chassis. This leaves the assembly order, sleeve key access and drive pin engagement to resolve.

## Mechanical interfaces

The raised end uses a 19 mm crank on the right, with shaft center (55, 40) in XZ. A 4 mm pin at (55, 59) drives a 4.5 mm wide horizontal slot. The specified travel is twice the eccentricity, 38 mm. Only the outward semicircle has space in the slot. The slot does not permit full rotation. An integral yoke extends through the guide wall. The printed cradle has an underside opening and removable top crossbar. The unpowered ball joint retains independent orientation with four simplified M2.5 × 30 fasteners. The populated shell includes screw head relief beside the power support. Confirm driver access and the strength of that support.

The shaft center, crank hole positions and envelope come from the [ROBOTIS XL330 drawing download](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/#drawings). ROBOTIS supplies a shared XL/XC model. The model spans 20 × 34 × 29 mm including both horns. Four modeled holes of diameter 1.6 on a radius of 6 mm face the crank. Verify tapping, hardware length and actual horn option before manufacture. XL330-M288 is a packaging candidate. Its load capacity for this head is unresolved.

The [Arduino simplified board](https://docs.arduino.cc/hardware/uno-q/) is retained between two end fences and removable keeper bars. The [Adafruit 5880](https://www.adafruit.com/product/5880) fits four panel posts, 20.32 mm pitch in both directions. The installed shaft points toward negative Y. No purchased knob is assumed. Check the underside component and plug clearances on the physical boards. Model sources retrieved December 23 2026 are pinned in mechanical/p2-parts.csv. The source sizes are 1410148, 1825334 and 791238 bytes in manifest order. Original STEP names are UNO Q simplified.stp, 5880 Rotary Encoder I2C STEMMA QT.step and XL,XC-330.stp. Redistribution terms require review before public release.

## Open design work

The model shows a single static position. No moving clearance, lift load, clamp preload, cable life, assembly sequence or physical operation is qualified. The case still needs service access for installing the yoke and motor, axial motor location, guide retention and top and bottom stops. The socket needs independent powered articulation and forward lean. Add enclosure splits, speaker chambers, a knob, center controls, remaining hardware, rear power entry, connector bodies, strain relief and local cables. The provisional Pi and two-wire head design are retained from P1 pending the interconnect decision. Do not order or print an entire set from this revision.
