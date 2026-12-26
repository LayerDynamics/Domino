# Domino BP03 and RC03

Both boards are required in the Domino stack. These are routed prototype designs pending integration and bench qualification. Open Backplane.kicad_pro and ../RoboticsCarrier/RoboticsCarrier.kicad_pro in KiCad 10. Run `python3 electronics/Backplane/verify.py` from the repository root with kicad-cli on PATH. It checks every schematic node, four TI order codes, all four direction and motor sense states, ERC, DRC, connectivity, schematic parity and three in-memory pin map mutations.

## Stack wiring

Use straight pin-for-pin IDC-20 cables. BP03 J1 goes to Control, J2 to System and J3 to RC03 J1. Control alone supplies VCTRL at 3.3 V. System receives pin 3 from C6 GPIO22 (3.3 V CMOS, 115200 8N1) and transmits on pin 4 to C6 GPIO23 (3.3 V CMOS). **UNO Q voltage compatibility:** connect BP03 J2 pins 1 (`GND`), 3 (`CTRL_TX`), and 4 (`CTRL_RX`) ONLY to a 3.3 V CMOS endpoint — either UNO Q STM32U585 `JDIGITAL` `D0 (RX)` / `D1 (TX)` (`Serial1`) or a 3.3 V USB-UART adapter on the head USB-C hub — and leave `BP03 J2.2 (VCTRL)` unconnected so the two 3.3 V regulators never fight. **Never** wire BP03 J2 directly to UNO Q `JCTL` or `JMISC` QRB2210 MPU pins (1.8 V domain) without a 1.8 V ↔ 3.3 V level shifter. Leave other System signal pins high impedance unless explicitly assigned. J4 is a receive-only debug tap on Control TX. J5 exposes GND, VCTRL, SDA and SCL.

| Odd | Signal | Even | Signal |
|---|---|---|---|
|1|GND|2|VCTRL|
|3|CTRL_TX|4|CTRL_RX|
|5|SDA|6|SCL|
|7|MOSI|8|MISO|
|9|SCK|10|CS_N|
|11|PWM1|12|PWM2|
|13|SERVO_TX|14|SERVO_RX|
|15|DIR|16|ENABLE|
|17|FAULT_N|18|HOME_N|
|19|GND|20|GND|

BP03 J6 accepts externally fused regulated 5 V on 2 oz (0.07 mm) outer copper. F1 feeds J7 (CTRL5) and F2 feeds J8 (SYS5) through separate Littelfuse 157 assemblies (bench baseline: F1 = 1 A, F2 = 3 A) and dedicated `U1`/`U2` (`LM74700QDBVRQ1`) + `Q1`/`Q2` (`BSC028N06LS3`) ideal-diode backfeed protection stages, with `D1` (`SMBJ5.0A`) clamping transients on the 5 V bus. C1, C2 and C3 are 10 µF 16 V X7R 1206 bypass capacitors on the underside. Reserve underside clearance. **Current P4 power lock:** keep J6, J7, and J8 isolated and unpopulated while UNO Q is powered via USB-C PD (5 V / 3 A) and actuators/audio remain on the D24V90F5 buck rail. Before ever energizing J6/J7/J8, measure branch inrush into C1–C3 and verify Littelfuse 157 fuse sizing at 1.5× measured steady-state branch current (bench baseline: F1 = 1 A, F2 = 3 A). Remove fuses only with supplies disconnected. All screw terminals use pin 1 ground and pin 2 positive. No voltage regulation is fitted on BP03. Check the external I²C pull-ups and total VCTRL load before fitting accessories.

## Robotics carrier

RC03 J2 taps GND, CTRL_TX and CTRL_RX. Avoid a second transmitter. J3 duplicates BP03 J5. J4 carries GND, VCTRL, MOSI, MISO, SCK and CS_N. J5 carries GND, PWM1 and PWM2. J6 accepts a normally open HOME_N switch to ground.

**J7 uses the normally closed loop introduced in RC01b.** Connect a normally closed dry contact between pin 1 VCTRL and pin 2 FAULT_N. R3 pulls a disconnected loop low. Never apply an external voltage. U3 requires ENABLE and FAULT_N high for Q1 (`AO3400A`) to energize K1 (`G2RL-1-E-DC5`, 16 A SPDT mechanical power relay, ~8 mΩ, with `D2` = `SS34` coil flyback diode and `D1` = `SS34` motor kickback clamp), forming the second series mechanical power relay downstream of `CutLoop K601`. The gate is combinational. Closing the loop with ENABLE high can restart power. An independent manually reset latching disconnect (`CutLoop`) is required upstream of J9. This signal circuit provides no safety rating, contact weld detection or isolation between grounds.

J9 accepts separately fused, interlocked regulated 5 V motor power on 2 oz (0.07 mm) outer copper. J10 feeds Torso J101 through K1's normally open contact (`11`–`14`). Use J10.1 to J101.1 as the full-current return and J10.2 to J101.2 for switched power. Route J8.2 to J105.2 adjacent to that return. Omit both pin 1 cable contacts on J8 and J105 to prevent a parallel motor return. The PCB pads remain grounded. An open power return can still stress data pins. No live disconnects. DIR high disables U2 and requests U1 transmission. DIR low listens. Use 57600 baud and release DIR after the last stop bit. R8 biases TTL from switched MOTOR_OUT to remove the always-on pull-up. Keep DIR low while motor power is absent and during transitions. Verify TX drive into the 4.7 kΩ pull-up, off-state current, servo logic margins, response timing and K1 release on the bench. RC03 adds U4 to block TX drive when the sensed rail is low.

R5 is now 330 Ω in series with TX. With an ideal low driver and only the 4.7 kΩ pull-up to 5 V, the divider gives 0.328 V at TTL. Actual driver drop, servo bias, return offset and cable capacitance change the result. Logic thresholds, edge timing at 57600 baud and powered-off backfeed remain unverified. This resistor does not make an open return safe. Bench only. Never hot-plug or disconnect a live cable.

U4 is a [TI SN74LVC1G97DBVR](https://www.ti.com/lit/ds/symlink/sn74lvc1g97.pdf). Tables 4-1 and 7-1 give TX_EN = DIR AND MOTOR_SENSE with B grounded on pin 1, DIR on pin 3 and MOTOR_SENSE on pin 6. The Schmitt inputs accommodate slow edges. R9 (4.7 kΩ) and R10 (10 kΩ) divide MOTOR_OUT to a nominal 3.40 V at 5 V, within TI's recommended 0–5.5 V input range. The divider draws about 340 µA. C4 bypasses VCTRL at U4.

This gate senses voltage at the carrier. It cannot detect a disconnected downstream cable, confirm the servo is powered, or guarantee lockout during brownout or rail decay. Measure the switching thresholds and timing against actual rail rise, bounce and decay. Check for TTL leakage and unwanted drive with a missing supply and direction asserted before connecting a servo.

## Mechanical and electrical limits

BP03 measures 52 × 55 mm, RC03 64 × 46 mm. The mounting patterns have changed. Do not reuse an earlier drilling template. Both have four 2.7 mm mounting holes 3.5 mm from adjacent edges. BP03 uses ground on both inner layers with VCTRL explicitly routed. RC03 uses In1 ground and In2 VCTRL. Verify board and harness clearances, cable strain relief, supply sequencing, fuse sizing, contact current and life, inrush, voltage drop, transient suppression, temperature rise and independent shutdown before use. No enclosure fit, fabrication, physical operation or safety qualification is implied by CAD checks.


## Layout comparison

Run `geometry.py` with KiCad 10's Python interpreter to read the saved boards.
Dimensions use the rectangular Edge.Cuts centre lines. Routing totals exclude
pours and via barrels. SCK lengths describe the board only.

| Metric | BP01 → BP03 | RC01b → RC03 |
|---|---:|---:|
| Area (mm²) | 5040 → 2860 | 7000 → 2944 |
| Routed length (mm) | 925.2 → 592.3 | 864.6 → 614.6 |
| SCK (mm) | 52.10 → 29.10 | 50.37 → 28.80 |
| Via count | 0 → 0 | 22 → 25 |
| Minimum load trace width (mm) | 2.0 → 3.2 | 2.5 → 3.2 |
| Positive load path (mm) | 58.00 → 23.17 | 48.78 → 25.26 |
| Positive load path (squares) | 29.00 → 7.24 | 19.51 → 7.89 |

J6 is now the centre terminal, with J7 left and J8 right viewed from the component
side with terminals below. The table uses the longer of the two J6 output routes.
The J8 path is 20.49 mm. Both paths exclude the fuse assemblies. For RC03 the load path sums J9.2 to K1.1 and
K1.3 to J10.2. It excludes relay internals and the coil and bias branches.
Each C1–C3 supply pad moved from 5.05 mm to 2.06 mm from the corresponding
logic supply pad, measured centre to centre.

For a uniform copper sheet, sum segment length divided by width to compare
series resistance at equal thickness and temperature. This estimate excludes
pad spreading, connectors, wiring, contacts and the ground return. Verify
actual drop with both outputs loaded and measure the motor rail separately.
