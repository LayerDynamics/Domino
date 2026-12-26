# CUT01 · P4 external stop and manual reset

**Engineering prototype only. Do not energize or order.** This circuit has single points of failure, no contact feedback and no functional safety rating. An accessible independent means of removing source power is still necessary. The stop only interrupts the motor branch. USB, logic, the regulator and the audio branch can remain live.

Open [CutLoop.kicad_pro](CutLoop.kicad_pro). The 64 × 46 mm two-layer station PCB has four 2.7 mm holes inset 3.5 mm and 3.2 mm main feed, output and return paths. Keep the panel switches off the PCB. Both switching contacts of the reset button must belong to the same momentary mechanism.

## Cable schedule

Use the [P4 carrier schedule](../rc03.csv), [Motor51 and Startup51 leads](../Power52.csv) and [local switch schedule](panel.csv). Identify pin 1 by the square pad and triangle, including on the rotated top row. Terminal numbers below are electrical numbers.

| Station | Pin 1 | Pin 2 | Function |
|---|---|---|---|
| J601 | J412.1 | J412.2 | Full-current return and fused +5 V input |
| J602 | RC J9.1 | RC J9.2 | Full-current return and switched +5 V output |
| J603 | RC J7.1 | RC J7.2 | Dry loop from 3.3 V to FAULT_N |
| J604 | S601 NC 1 | S601 NC 2 | Maintained stop, push to open, twist to release |
| J605 | S602 NC 1 | S602 NC 2 | Reset released |
| J606 | S602 NO 3 | S602 NO 4 | Reset pressed |

J603 floats relative to the station power circuit and closes only when K602 is energized. Never jumper J603 to a supply on this board. The six tether conductors are two full-current pairs and one signal pair. Keep both main returns intact. Do not populate cable pin 1 at either RC J8 or Torso J105. Route their pin 2 data conductor alongside J10.1 to J101.1. A return failure can still cause logic backfeed via protection devices or host wiring. Bench only, no hot-plugging or live disconnection. Remove all supplies before handling any connector. Verify continuity with the assemblies disconnected, including switch action and markings on the actual contact blocks.

## Parts and primary data

| References | Qty | Selection and evidence |
|---|---:|---|
| S601 | 1 | [Omron A22E-M-01](https://www.ia.omron.com/products/family/1111/lineup.html) 40 mm mushroom, one NC contact. See [contact ratings](https://www.ia.omron.com/products/family/1111/specification.html). |
| S602 | 1 | [Omron A22NN-BGM-NGA-G102-NN](https://www.ia.omron.com/products/family/3443/lineup.html) green full guard, momentary, screw contacts. [Terminal diagram](https://www.ia.omron.com/data_pdf/cat/a22n_m22n_a30n_a254-e1_4_13_csm1045427.pdf?id=3451) uses code 102 for NO and NC. |
| K601 | 1 | [Omron G5LE-1 DC5](https://components.omron.com/us-en/system/files/2026-03/datasheet_pdf/K100-E1.pdf) power relay. Pins 2 and 5 coil, 1 common, 3 normally open, 4 unused. |
| K602, K603 | 2 | [Omron G6K-2P DC5](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf) nonlatching through-hole signal relays. Observe coil polarity. |
| J601–606 | 6 | [Phoenix Contact 1715721](https://www.phoenixcontact.com/gb/products/1715721) MKDS 1,5/2-5,08 terminal block. Confirm conductor preparation and torque against the actual part. |
| D601–603 | 3 | [Vishay 1N4007-E3/54](https://www.vishay.com/docs/88503/1n4001.pdf) axial coil suppression, banded cathode at pin 1 on the positive coil side. |
| F601 | 1 | [Littelfuse 0453.500MR](https://www.littelfuse.com/products/fuses-overcurrent-protection/fuses/surface-mount-fuses/nano-2-fuses/453) 500 mA fast surface-mount fuse on the control branch. F502 remains upstream of the motor path. Both selections require fault-current and clearing review. |

The G6K library uses IEC contact names. Map A1/A2 to package pins 1+/8−, 11/12/14 to 3/2/4 and 21/22/24 to 6/7/5. The first number of each three-pin group is common, followed by NC and NO. The data sheet drawing is a bottom view. Leave 12 and 22 unconnected.

## Expected operation

1. With S601 released, F601 and S601 supply PERMIT. A released S602 energizes K603 through J605. K603 contact 11–14 holds READY, and 21–24 enables J606. Restoring power or untwisting S601 alone leaves K601 and K602 off.
2. Pressing S602 now powers RUN through J606. K602 contact 11–14 holds RUN after release. K601 connects J601.2 to J602.2. K602 contact 21–24 closes the logic loop. The relay contacts can change at different times. Firmware must keep ENABLE and DIR low through reset and require a separate arm action.
3. Pressing S601 breaks the control feed. After release of all three relays, J602.2 is disconnected and J603 is open. A reset held during restoration cannot energize K603 until it is released. A fresh press is then required.

The logic circuit can restore actuator power on reset if RC03 ENABLE is already high. A welded K601 can leave J602 live after stop. A welded K602 loop can falsely indicate readiness. A welded hold contact or shorted reset NO can restart without a new press. Neither the logic loop nor the control software proves isolation. K603 prevents ordinary held-button restart only after complete dropout. Diode clamps slow release, and short brownouts can retain state.

## Electrical screen and open measurements

Design point is regulated 5 V DC at J601, dry indoor bench conditions near 23 °C. Never apply the 12 V input bus. The two G6K coils draw 21.1 mA each and K601 draws 79.4 mA nominal. The station therefore adds about 121.6 mA or 0.61 W when engaged. Their room-temperature pickup bounds are 4.0 V and 3.75 V respectively. Validate switch minimum load, connector drop, fuse resistance and coil voltage across the source tolerance and full temperature range before specifying a usable range.

Three [XL330-M288](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/) at the 5 V stall point total 4.41 A. Adding RC03 K1 and the station gives about 4.61 A before other small loads, or about 6.11 A including the P4 1.5 A audio assumption. This is a screening scenario. It exceeds the G5LE data sheet's 4 A inductive test point at 30 V DC. Its 8 A resistive rating does not establish a 5 V servo interruption rating. A 100 mΩ contact resistance assumption for each of two series power relays alone gives roughly 0.89 V combined drop near that motor demand. Include tether copper, return, fuse and connector drops. No loaded operating current is qualified.

Before any motion, resolve motor load interruption, regeneration, inrush, branch and individual lead protection, return faults, switch low-load reliability, connector retention, separation of logic and power wiring, contact welding, loaded voltage and thermal limits. Independently measure coil pickup, release, loop timing and residual motor voltage. Establish physical shutdown time with the actual suppression and inertia. No powered results are included.

## Reproduce the checks

From the repository root, run `DOMINO_CHECK_DIR="$HOME/.domino/p4-check" bash electronics/DominoP4/check_connectors.sh` after creating that private directory. The suite exports native XML, runs ERC, DRC and parity, simulates stable relay states from actual connected contacts, tests held reset, stop priority, full supply loss and nine single faults, and checks the separate motor and audio paths across 16 ideal contact combinations. These checks do not model relay delays, contact bounce or power integrity.
