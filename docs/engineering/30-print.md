# Domino P4 • printed five-bar drive

Start with the exposed drive (archived domino-p4-drives.FCStd) and the assembled product (archived domino-p4.FCStd). The higher setting (archived domino-p4-high.FCStd) shows the drive alone. This revision supersedes the spring, bearing seat, post and rod details in 27–29.

![Spring and anchor arrangement](domino-p4-counterbalance.png)

## Parts to obtain

* Two [Century Spring TO-5124RCS](https://www.centuryspring.com/shop/to-5124rcs) right-hand music-wire torsion springs. Use the same hand on both sides, turning the second assembly 180° around vertical. Free angle 135°, nominal wire 1.14 mm, OD 12.04 mm, ID 9.75 mm. **The stock 50.8 mm legs require shortening.** Have a spring shop trim and deburr the unloaded legs, leaving 17 mm of straight wire from the tangent on the post side and 11.5 mm on the crank side. Preserve bends and winding.
* Four 3 × 10 mm steel dowels, two per drive. Twelve countersunk M2 × 6 screws with 4 mm heads for six keepers. Six goBILDA 1600-0416-0006 bearings. Retain the [metal shafts, washers and motor hardware](28-p4-joints.md). Omit the M17 rings. Use the pan in the new assembly, since each post mounting hole moved 12.5 mm.
* The [manufacturer configurator](https://www.product-config.net/catalog3/d/century/cad.html?id=TO-5124RCS) generated the [STEP library](../../mechanical/stock/TO-5124RCS/). File names give winding from free in degrees. The assembly macro trims the two legs after import. The nominal winding pairs for upright, sleep and lean are 50/50, 102/102 and 99/41. Add 10° for high. Keep within the configurator's 115° limit. High sleep leaves only 3° nominal margin. Verify actual travel before powered use.

## P1S preparation

1. Open P4-plate.stl at 100% scale as a single plate with 18 parts. The individual files are for replacements. Use the current nominal dimensions without compensation. Check pin and bearing retention directly on the printed parts during assembly.
2. Select the P1S and matching filament profile. Start with normal automatic supports at 35° with support on the model allowed. Inspect the preview under the raised webs, around the posts and inside the bores. Remove all support before fitting hardware. Use the supplied orientations, 0.4 mm nozzle, 0.20 mm layers, five walls and 40% gyroid as a starting point. PLA+ for fit, ASA for a candidate working set. Check underside bridges and support the raised rod webs where needed. Keep support out of seats. Use the correct machine and material profile.
3. Clean edges, hand tap the 1.7 mm pilots M2 × 0.4 and check 16.16 × 4 mm seats. Seat bearings against the 13.8 mm shoulder openings using pressure on the outer race. Fit keepers on crank outer faces and rod inner faces. Tighten evenly by hand and confirm free rotation without shield contact.

![Exploded elbow](domino-p4-elbow.png)

## Assembly and service

1. Dry assemble without springs using the metal joint stacks in the elbow detail (archived domino-p4-elbow.FCStd). Confirm the raised rods clear the posts through folding. Check both individual drives before joining at the carrier.
2. With power disconnected, support the head and fixture the cranks. Fit each crank dowel flush outside with 3 mm projecting into the spring bay. Use the nearer post hole for 50° or farther for 60°, also projecting 3 mm toward the spring. Leave the other hole empty.
3. Fit each 7.5 mm OD guide over its 6 mm shaft inside the coil. Seat the long leg against the post pin. Use a captive winding tool and eye protection to bring the short leg onto the crank pin in the direction that tightens the coil. Secure the shaft stack before releasing the tool. Stop if either leg can slip past its pin. Do not rely on friction from a loose printed hole.
4. Check both legs stay seated, guides run free, pins remain fixed and wiring clears the links at each pose. For adjustment, disconnect power, support the head and restrain the crank. Capture the short leg and unwind fully before extracting either pin. Move both post pins to the same setting and repeat assembly. Replace posts with loose holes or keepers with stripped threads.

## Choosing preload

**Historical counterbalance estimate.** The [head-mounted System](../../mechanical/p4-electronics/README.md) changes the moving mass and its center of gravity. Weigh the assembled head with the retained stack, hub and dressed cables before setting spring preload.

The earlier nominal 599 g moving payload starts at 50°. In sleep the 60° setting overbalances it by about 11 and 9 mN·m. For the 755 g case, the rear drive in lean needs an estimated 106.6 mN·m at 50° or 90.7 at 60°. The 104 mN·m screening target is provisional. These are static estimates using assumed display and harness masses. The installed spring relaxes slightly to contact the stops. CAD tang gaps at nominal winding were 0.15–0.42 mm.

The six saved configurations showed at least 0.785 mm coil-to-guide and 4.507 mm spring-to-rod clearance. Check intermediate travel on the bench. The print kit covers the 18 drive parts only. It excludes the pan, head, upper articulation and metal hardware. Printed links need physical checks for layer strength, creep, pin retention, spring seating and repeated folding under the actual head before unattended use.
