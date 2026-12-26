# P4 joint design and assembly inspection

**Earlier revision.** Use the [current P4 print and service guide](30-print.md) for springs, bearing retention, mounting and load estimates.

Open the installed assembly (archived domino-p4.FCStd), the mechanism (archived domino-p4-drives.FCStd) or the exploded front elbow (archived domino-p4-elbow.FCStd). The exploded file separates components for inspection. All dimensions below are nominal millimetres.

![Front elbow with removable rings highlighted](domino-p4-elbow.png)

## Purchase and fabrication split

| Quantity | Part | CAD provenance |
|---:|---|---|
| 6 | [goBILDA 1600-0416-0006](https://www.gobilda.com/6mm-id-non-flanged-ball-bearing-16mm-od-4mm-thickness-2-pack/) 6 × 16 × 4 | Manufacturer STEP |
| 2 | [1521-0008-0040](https://www.gobilda.com/1521-series-6mm-id-spacer-8mm-od-4mm-length-4-pack/) elbow spacers | Manufacturer STEP |
| 3 | [1521-0008-0060](https://www.gobilda.com/1521-series-6mm-id-spacer-8mm-od-6mm-length-4-pack/) wrist pair and rear bell spacer | Manufacturer STEP |
| 1 | [2100-0006-0150 stainless shaft](https://www.gobilda.com/6mm-shaft-stainless-steel-150mm-length/) | Manufacturer STEP trimmed and drilled for three pins. Check stock fit before machining. |
| 3 | [ROBOTIS XL330-M288-T](https://shop-global.robotis.com/shop/item.php?it_id=902-0163-000) | XL/XC330 family model. Load rating for this application remains open. |
| 12 | [PHS M2 × 6 TAP](https://emanual.robotis.com/assets/images/dxl/x/x330/x330_horn_screw.png) | Local envelopes with reduced pilot section to represent formed threads |
| 8 | [M3 × 6 button](https://www.accu.co.uk/api/product-datasheet?id=795623) for six shaft ends and two stubs | Candidate fastener, simplified envelope |
| 4 | [M3 × 5 button](https://www.accu.co.uk/socket-button-screws/8100-SSB-M3-5-A2) through cabinet to yaw plate | Candidate fastener, simplified envelope |
| 2 | [M2 × 8 button](https://www.accu.co.uk/socket-button-screws/252903-SSB-M2-8-A2-R360) on yaw clamp | Candidate fastener, simplified envelope |

Manufacturer downloads and SHA-256 values are in [p4-parts.csv](../../mechanical/p4-parts.csv). Check the actual screw heads, thread engagement and material compatibility before ordering. The motor mounts, posts, links, threaded rings, flanged stubs, washers, leveling pins, bushes and shim are custom. The pan and cap bolts remain preliminary envelopes.

## Assembly order and interfaces

1. Machine the link eyes in metal. Each 16 mm seat is 4 mm deep with a 13.8 mm shoulder opening. Install bearings from the outboard side of each crank and inboard side of each rod. Install the six M17 × 0.5 rings before joining links. Each ring is 1.9 thick with a 13.8 bore and two 0.8 pin holes on a 15.1 pitch circle. Threads are nominal cylinders. Verify thread relief, tool access, locking and shield clearance on a sample. Do not print these fine threads as final load-bearing parts.
2. Face and tap the 6 mm shaft sections M3 × 0.5. The 12 front pin has a through thread. The 21.5 rear and 36 carrier pins use 7 deep nominal threads at both ends. Fit six 8 OD × 3.2 ID × 0.6 end washers. The washer must overlap the inner race. A bare button head can pass through the bearing bore.
3. Front stack from inboard to outboard is 4 bearing + 4 spacer + 4 bearing. Rear stack adds 3 bell + 0.5 shim + 6 spacer ahead of the same 12. Carrier stack is 4 bearing + 6 spacer + 16 carrier + 6 spacer + 4 bearing. These are line-to-line sums. Select actual shims after measuring axial play so tightening does not bind either race.
4. Fit the 4 mm base, 5 mm transfer and 3 mm carrier headed leveling pivots before closing the links. The grip lengths are 11.9 at the base, 11.2 at transfer and 16.1 at the carrier. Two 1.65 bushes locate the reference link. Heads depict the set condition. Check riveting access and side clearance.
5. Capture each base motor in its saddle and cap. Seat the flanged stub in the inner post. The crank journal is a plain 6.2 bore on a 6 stub. Check coaxiality and wear. Attach the cranks to the output horns before closing the elbow assemblies. Each horn has four screws on a 12 pitch circle through a 3 web. Install the yaw clamp, then the 3 thick plate, then the recessed cabinet with four M3 screws.

## Verification boundary

The early four-document check applied to the P3-derived assembly. See the [P4 workflow](p4-workflow.md) for current checks.

The CAD documents are static solids. Nominal contact does not set an interference fit. Prior to release, measure journals, bores, head mass and centre of gravity. Bench-check a single elbow with the selected screws, then hand-check the loaded linkage across the full travel for binding, play, cable clearance and loss of support. Torque, deflection, fatigue, continuous path clearance and physical performance remain unqualified.
