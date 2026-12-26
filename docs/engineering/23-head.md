# DMO-23 · P1 populated head

Full assembly (archived domino-p1.step) · [Parts and vendor STEP hashes](../../mechanical/head-parts.csv) · [Planning BOM](planning-bom.csv) · [Neck harness analysis](../../mechanical/neck_flex.cpp)

![Populated assembly and sectioned neck with exterior parts hidden](domino-p1.png)

## Design decision

The P1 configuration adds a removable Pi 5 in the head to keep CSI, HDMI, USB, I²S and I²C above the pivot. The UNO Q remains the body controller. The proposed data link is a local wireless connection. This introduces a second computer, radio dependency, heat and moving mass. AI compute can still be separate. The shell uses 188 mm outside width above the sleep shoulder, 86 mm main depth, a removable 6 mm front bezel and 250 mm neutral overall height. R5 remains available separately. Recalculate the neck and tip stability from the populated prototype before actuator selection.

## Physical parts and routing

| Qty | Source | Placement and local interconnect |
|---:|---|---|
| 1 | [Waveshare 5inch HDMI LCD (H) V4](https://www.waveshare.com/5inch-HDMI-LCD-H-V4.htm) | Front cartridge. Route micro HDMI to HDMI from the Pi top edge around the right side. Use the left pocket for the micro-B touch cable and route across the roof to a USB-A port. |
| 1 | [Raspberry Pi Camera Module 3 Standard](https://pip.raspberrypi.com/categories/1207-design-files) | Visible-light autofocus model centered above screen. Use a [15-to-22 Standard-Mini camera cable](https://www.raspberrypi.com/quickstart/raspberry-pi-camera-module-3/). Pass behind the sensor row to a CAM/DISP socket, separate from the moving loop. |
| 2 | [Adafruit 6049](https://www.adafruit.com/product/6049) | ICS-43434 ports 126 mm apart, facing forward. Offset the lower PCB microphone apertures to the shell holes. Strap LR opposite on the pair. Route short clock, word-select, data and return together. |
| 2 | [Adafruit 3923](https://www.adafruit.com/product/3923) | 8 Ω, 1 W, one behind each side grille. Use separate gasketed seats, twisted pairs along the side walls. |
| 1 | [Adafruit 6513](https://www.adafruit.com/product/6513) | Dual MAX98357A at lower left. Share clock and frame timing with the input pair, use separate output data. Check full-duplex audio before freezing the interconnect. Limit drive and verify on dummy loads before connecting the 1 W drivers. |
| 1 | [Adafruit 5396](https://www.adafruit.com/product/5396) | VL53L4CD to the left of the camera. The Adafruit STEP identifies the board as VL53L4CD v2 but labels the package VL53L0X. Accept the board outline for packaging only. Check active apertures, cross-talk and range with the real module. |
| 1 | [Adafruit 5378](https://www.adafruit.com/product/5378) | Right-angle VEML7700 on the right. Its sensitive edge faces forward. Carry the I²C pair across the upper rail to both sensors. Verify display light rejection. |
| 1 | [Raspberry Pi 5 2 GB](https://pip.raspberrypi.com/categories/892-raspberry-pi-5) | Rear vertical mount, ports at upper and right edges. Model is the common Pi 5B no-graphics assembly. See [vendor license](../../mechanical/raspberry-pi-5-LICENSE.txt). |
| 1 | [Pololu 2866 D24V90F5](https://www.pololu.com/product/2866/resources) | Lower right, 5 V buck. The manufacturer supplies a common mechanical model for D24V60F5 and D24V90F5. Use [board labeling](https://www.pololu.com/product/2866) for terminal identification. |
| 2 leads | [Adafruit 6179](https://www.adafruit.com/product/6179) | Two separated 20 AWG silicone conductors, 1.5 mm nominal OD. CAD uses swept insulation solids. These are authored routes, not manufacturer cable models. |

Left and right are from the front of the unit. Model colours are assigned for legibility. The [Adafruit library](https://github.com/adafruit/Adafruit_CAD_Parts/tree/0be074c1c4855bdb660f1d18809d5897756d6f3c) supplies the breakout and speaker models. Check all vendor reuse terms before redistributing the combined geometry.

## Moving harness

1. Reserve a protected, separately switched and current-limited nominal 24 V branch in the base. Keep it disconnected during mockup. Bring both conductors to the rear entry at X 14 and 16, Y 45, Z 39 mm. The CAD starts at that service plane. The upstream harness and supply protection are outside this model.
2. Pass the unterminated pair through the guide slot. Turn upward on an 8 mm centreline radius into the hollow slide, through the offset dowel clearance and the 7 mm ball bore. Keep the wire clear of the sliding slot edges. Add a radiused liner and clamps after measuring insulation and available space.
3. Above the cap, form an inverted U of 18 mm radius in the space between the display and Pi. Its crown moves 19 mm as the head drops 38 mm. Return toward the front at Y −22. Bend toward the regulator and then into the left pair of input holes. The return ends at X 33.04, Y −9, Z 163.70 and feed at X 33.04, Y −9, Z 158.70 in neutral. The model ends just before the pads. Add service disconnects outside the moving span. Never feed the input voltage directly to head peripherals.
4. CAD centreline lengths are 268.14 mm return and 274.28 mm feed. These exclude termination, clamp and service allowances. Do not cut to these lengths without testing a sample. Check 8 mm minimum designed bend against fatigue data, then cycle an unpowered harness through all motions. Reject rubbing, pinching, loop inversion or tension at either termination.

The intended 5 V output requires separate protected distribution and a compliant Pi power interface. A bare buck does not negotiate USB-C PD. Check [Pi supply requirements](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#power-supply), inrush, connector ratings, rail droop, regulator derating and ventilation under simultaneous load. The current layout leaves little clearance for cooling hardware. No live electrical test or final power board is implied.

## CAD inspection and assembly order

Open the 3-position neck inspection assembly (archived domino-harness.step) for a lighter view of the moving pair. It shows the same hardware at 0, 19 and 38 mm drop. Stations are displaced along Y solely for inspection. Hide the guide, slide, stud and cap to see the wire paths. The red feed occupies X 14 and the return X 16 at the bore. Reversing their order crosses the two upper turns.

1. Start with R5 as the unchanged base. The loaded assembly replaces the head shell. The old sleep pocket receives the lower portion. The wider section starts at Z 140, leaving nominal 2 mm above the 100 mm torso rim at the 38 mm drop. This small allowance needs a real tolerance stack.
2. Offer the two speaker gaskets to the side lands. Fit the two mic boards at the top outer holes, lens at Z 231.7, ToF on the left and lux sensor facing forward on the right. The lux window spans Z 233–242. Package projection spans Z 235.57–238.07.
3. Align the rear computer with the four bosses, then the amplifier and regulator with their stepped support plates. The pilots are design features only. Verify screw choice, access, retention and pilot sizes with a coupon. Confirm that the Pi can be inserted and removed without damaging the sensor boards. Consider splitting the rear wall for tooling access before printing. Speaker chambers and gaskets are not modeled.
4. Test-fit the local harness and install the screen last. Straight exit gauges of 22 × 10 × 20 mm at HDMI and 22 × 6 × 8 at USB clear the revised wall. These gauges only check shell access. Local pigtails, connector bodies, antenna keep-outs and plug insertion paths still need measurement. Check the common I²S clock requirements and Linux driver pairing before ordering a carrier.

## Evidence and limits

The full assembly contains nine distinct vendor models and eleven component instances. Duplicate speakers and microphones share their respective sources. Two author-routed power wires and 17 structural parts bring the total to 30 named STEP roots. The head controller is a P1 choice, not a requirement for the open Domino Control platform. The display file is the same revision checked in DMO-19. A common model is used for memory variants of the Pi 5.

The placement check uses conservative envelopes for complex electronics, the actual display shape at its seat and per-solid checks at mounting lands. The straight lift tests exercise three stations and compare the nested shell and bezel with the torso. Mechanical limit checks deliberately displace the shell and enlarge the cable probe. The independent wire separation test samples both centre lines and subtracts their radii. Nominal minimum gap is 0.50 mm at each neutral station. The deliberately crossed pair fails.

The pivot assessment uses a smooth interpolation from the stationary bore to a head-following loop. It samples 7,437 orientations at integer degrees, respecting the R5 angle limits, in 0.25 mm steps near the ball. Minimum nominal insulation margins were 1.443 mm to the stud and 3.606 mm to the cap, with 0.453 mm between leads. The largest modeled change in the 40 mm transition length was 0.325 mm. These are geometry estimates. The model does not solve friction, elastic deformation, conductor tension, repeated motion or collision of every component at every possible pose.

## Build

Use Open CASCADE with the existing project toolchain. Supply a fresh external directory to keep downloaded originals separate from project outputs. The model is large. Allow several minutes for import and export.

```sh
tools/fetch-head-cad.sh "$OUT/sources"
tools/build-head-cad.sh "$OUT/build" "$OUT/sources"
```

The fetcher checks each extracted file against the SHA-256 manifest. The build creates the full STEP, a separate three-station harness STEP, a reader and the clearance checks. Use only verified inputs. CAD quantities, materials and density from DMO-20 are obsolete for P1. The assembly is for unpowered packaging review. Do not use it to release a print, power board or purchase order.
