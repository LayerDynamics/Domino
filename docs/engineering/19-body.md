# DMO-19 · R4 static packaging and bench interfaces

Desktop posture (archived domino-r4.step) · Nested posture (archived domino-r4-sleep.step) · [C++ geometry](../../mechanical/body.cpp)

![Left, three front panels and a drawer pulled partway out. Right, nested head and one wide panel.](domino-r4.png)

These files are reference solids. The rendering shows the exported shells without the electronics, with the left drawer displaced 51 mm for visibility. The two files use different fixed support lengths. Neither is a powered neck or an articulated motion validation. Use the STEP files for measurements. The earlier R3 flat gauges still describe the earlier linkage.

## Geometry and exchange interfaces

Dimensions are in millimetres, measured from the desk at Z zero with the front facing negative Y.

| Feature | R4 definition | Check before committing |
|---|---|---|
| Torso | 172 wide × 126 deep × 95 high on four 5 mm pads | Cable exit, tip stability and service access |
| Head shell | 152 × 86 × 102 plus removable 6 deep frame | Weigh a populated cartridge, establish its centre of mass |
| Overall height | 225 in desktop position, 187 nested | 38 change with 15 inside torso. Check pinch and power-loss support |
| Front | Three 47 × 60 × 4 panels on 48 pitch or a 143 × 60 × 4 maker plate | Six 3.4 holes at X −48, 0, 48 and Z 17, 69. Design fastener retention |
| Drawer | 66 × 35 opening in left wall, 90 × 41 face, 3.4 holes at Y ±39 and Z 33 | 4.3 material remaining beside each hole. Add board retention and cable restraint |
| Support | 36 OD, 28 bore, 12 × 24 side entry, 0.3 radial location clearance | No torque transmission, fastener or strain relief qualified |
| Display | 111.3 × 67.8 window, PCB mounting 115 × 84, four 3.2 holes | Measure gasket, plug bodies, bezel loading and finger access |

The drawer check bounds its straight extraction path with cables unplugged. A 19 × 11 plug gauge clears the face and a 24 × 15 gauge fails. Positive volume intersections are checked after reimport for every pair of shell solids. Contact without penetration is allowed. The body generator checks both vendor models against the shell geometry separately and rejects a deliberate 2 mm display displacement. It does not measure printed tolerances. The head and torso need a print orientation, support or shell split study before use. Preview tessellation discarded degenerate triangles. No mesh is released for printing.

## Candidate selection

* Use the [Arduino UNO Q hardware files](https://docs.arduino.cc/hardware/uno-q/) and [simplified STEP archive](https://docs.arduino.cc/resources/models/ABX00162-step.zip). The measured component envelope is 69.105 × 53.343 × 16. The PCB rests at Z 24. Low rails leave 1 nominal gap under the lowest modeled part. Verify the actual board revision and the two rail contact strips.
* The candidate [Waveshare 5inch HDMI LCD (H) V4](https://www.waveshare.com/wiki/5inch_HDMI_LCD_%28H%29_V4) has 800 × 480 pixels with a listed 108 × 64.8 active area and 2 W consumption. Its [vendor STEP](https://www.waveshare.com/w/upload/8/83/5inch_HDMI_LCD_%28H%29_V4.zip) measures 122 × 89.5 × 15.4 including the PCB. Its modeled 109.3 × 65.8 face recess is offset 3.2 vertically from the module centre. The bezel follows that recess. The four mounting axes passed a 3 mm gauge. This is a fit candidate only. No screen was ordered or connected.
* For the first display bench use an externally powered USB-C multiport adapter with HDMI and USB data for touch. The [Arduino manual](https://docs.arduino.cc/tutorials/uno-q/user-manual) and [datasheet](https://docs.arduino.cc/resources/datasheets/ABX00162-datasheet.pdf) describe powered hub operation and the shared display path. Do not plan simultaneous JMEDIA DSI and USB-C DisplayPort. Moving the single connector to a hub changes the present ADB topology. Establish an independent recovery path before switching. No USB power negotiation or motor supply is qualified.

## Rebuild and verification

From the checkout with Open CASCADE 7.9 and C++17, extract both vendor files into an external directory and run the following command. CASROOT defaults to the Homebrew installation prefix.

```sh
./tools/build-body.sh "$parts/UNO Q simplified.stp" "$parts/5inch HDMI LCD (H) V4.stp" "$parts/build"
```

The checked input hashes are SHA-256 of the extracted STEP files.

| Part | SHA-256 |
|---|---|
| UNO Q | `0be7caccc4b64064472271e015b6a8e43a23c6840685840ac9545501fd07f1d0` |
| LCD | `3f99acadc2740686fdfccea0e5038a4a1089b50f87ef3a17e33d56b235d4b6b9` |

## Live electronics access

Modules → Connected Devices reads Linux sysfs through the dedicated UNO Q connection. Watch refreshes while the tool remains selected. A lost connection invalidates visible rows. Reserved I²C addresses are excluded from the accessory count. No active bus reads or writes are issued. The Linux chip offsets under GPIO → Digital I/O do not identify Arduino header pins.

Build [domino-inspect](../../firmware/boards/uno-q/inspect.c) with `zig cc -target aarch64-linux-musl -static -Os -std=c11 firmware/boards/uno-q/inspect.c -o "$parts/domino-inspect"`. Install that executable as `~/domino/domino-inspect` on the verified board. The only operations are `health` and `lines`. Health reports kernel thermal zones and available storage. Line metadata uses read-only information ioctls. Neither command requests a line, probes a bus, or measures rail current. The ADB account lacked read/write access to all three I²C nodes and the SPI node at inspection. Keep the existing ownership and access policy.

## R4-L vertical slide study

Extended (archived domino-r4-lift-0.step) · Halfway (archived domino-r4-lift-19.step) · Nested (archived domino-r4-lift-38.step)

All three files use the same 13 solids and three-panel front. The fixed LiftGuide spans Z 9–81. Translate LiftSlide, Head, CartridgeBezel and the installed display together along negative Z by 0–38 mm. The slide OD is 27.2 in a 28 bore, giving nominal 0.4 radial clearance. Guide engagement grows from 27 to 65 mm. The lower rim ends 3 mm above the locating boss at full insertion. The rear slot must stay aligned with the guide cable port.

The build tool checks the continuous vertical sweep using bounding prisms for the shell, frame and display plus an annulus for the slide. It tests against the fixed components and imported board, then writes and reopens each pose. A separate 1 mm lateral displacement collides with the guide and a 42 mm drop collides with the boss. These checks assume perfect axial alignment. They exclude harness bending, material deflection, friction and manufacturing deviations.

Do not power this design. It has no retention, anti-rotation key, mechanical end stops, load support or drive. Size those features before combining lift with pitch and lean. The original rendering above depicts the fixed supports.
