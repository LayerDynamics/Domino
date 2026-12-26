# Domino P3 | Folding neck and modular CRT enclosure

Historical design study. The prototype generators and intermediate assemblies have been retired. See the [P4 assembly](../../mechanical/README.md) for the maintained model.

![Raised assembly](domino-p3.png)
![Forward reach](domino-p3-look.png)
![Folded assembly](domino-p3-sleep.png)

The images use CAD meshes with presentation materials and illustrative screen pixels. Body styling and movement requirements remain BODY-01 through BODY-04, V07 through V10. P2 is retained for comparison.

## Driven elbows

The current assembly uses two shoulder and two elbow actuators. Open ElbowDriveLeft and ElbowDriveRight. Each lower link incorporates a saddle with a bolted cover. An XL330 family output horn attaches to a four-hole flange integral to a stepped axle. The round journal turns in the lower link bearing. A double-flat end engages the upper arm directly. The two previous free-running upper elbow bearings are removed. The separate elbow motors must track one another. This adds moving mass. Confirm axial location and retention of shafts and motor housings, screw engagement, cable and connector access, torque and overload behavior before printing a complete set. The wrist is still passive.

## Dual shoulder drives

![Two mounted XL330 drives](domino-p3-drives.png)

DriveLeft and DriveRight each contain a [ROBOTIS XL330 family model](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/#drawings), saddle, clamp, coupler and eight simplified fasteners. The four pins on each orange flange enter holes in its corresponding lower link. Both drives share the shoulder load. They do not control two separate axes. Each bracket stands on the base pan. The fixed shaft is supported inboard. The pitch fork and roll bridge are joined by a native FreeCAD fusion with a reinforcing web.

These are static installations. Validate horn screws, pin clearances, axial capture, large cantilever loads at the inboard supports, load sharing and motor sizing before applying power. The earlier exterior images show the original skin. The new isolated view shows the corrected internals. The maintained documents are the files generated in W under elbow.FCStd, elbow-sleep.FCStd, elbow-look.FCStd, ElbowDetail.FCStd and Elbow.step, copied to the respective domino-p3 filenames.

## Geometry

The nominal shoulder axis is (Y0, Z28) mm. Two equal 50.91 mm links on each side connect it to the pitch axis. Elbows fold rearward. Pitch, roll and yaw are separate joints. The base-mounted electronics leave the neck free of computing hardware. An unpowered linkage cannot hold these poses under gravity.

| Drawing | Pitch axis Y, Z in mm | Head angles in degrees, pitch / roll / yaw | Bonnet top in mm |
|---|---|---|---|
| Upright | 0, 100 | 0 / 0 / 0 | 250 |
| Looking down | −25, 78 | 8 / 5 / 12 | 232.83 |
| Sleep | 0, 46 | 0 / 0 / 0 | 196 |

The 54 mm drop seats the head 4 mm below the rim. The aperture is 206 × 146 mm. The housing is 214 mm wide. A 20 degree deck accepts three panel sections. The horizontal side apertures are provisions for expansion. There is no installed GPIO extension board.

## Source and rebuild

The 13 CAD inputs in mechanical/p3-parts.csv are pinned by extracted SHA-256, checked 2026-12-23. The [goBILDA bearing](https://www.gobilda.com/6mm-id-non-flanged-ball-bearing-16mm-od-4mm-thickness-2-pack/) is a simplified manufacturer solid. Nine positions require five two-packs. The [switch](https://www.adafruit.com/product/1119) and [jack](https://www.adafruit.com/product/610) use Adafruit geometry. The 3102 arcade joystick was discarded for size. The UNO Q model is simplified. Recheck the distance sensor optical package against the actual 5396 revision. FreeCAD reported complex STEP record warnings during vendor import. The saved shapes passed geometric validity checks, which cannot confirm tiny manufacturer details. Verify redistribution rights before publishing vendor solids.

## Open mechanical work

* Qualify the elbow drives and resolve wrist actuation, axial retention, preload, cable paths, stops and a safe unpowered rest. An extra lateral translation or base lean axis is absent. Roll only tilts the head. Determine head mass, center of gravity and usable holding torque before selecting the drive.
* Verify the integral fork web, support both sides of the yaw moment, and resolve fastener and bearing fits. Spacers and anchor geometry are preliminary. Carry out structural, fatigue and tipping checks.
* Complete board attachment, display latching, controller retention, panel electrical interfaces, service access, speaker seals, sensor windows and wiring. Camera Module 3 needs compatible CSI hardware. P3 includes no Pi and no verified camera data path. The jack is a packaging selection only.
* Resolve the independent compute option, external GPIO access, optional battery mounting and print tolerances. No print set or procurement release is implied.
