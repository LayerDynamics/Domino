# Panel51 U52 and head capacitance qualification

Run `python3 -B tools/p4-head-thermal.py` and `python3 -B tools/p4-uhp-fault.py`.
The former checks KiCad netlists and branch wiring, prints thermal requirements,
replays the matched 21.3358 mA guard and runs a separate split-load sensitivity
model. The latter retains prior overcurrent and fault cases. Neither energizes a unit.

## Capacitance by rail

| Location | Nominal connection | Evidence |
|---|---|---|
| Startup51 H_VIN, H_MID, H_OUT | C801 100 nF, C803 1 µF, C805 1 µF respectively | KiCad, C802/C804 are timing parts |
| J206 to J207 | No bulk capacitor on the adapter | HeadAKeyed and harness |
| UNO Q DC_IN | C2631 0.1 µF directly at JANALOG1.8 | [ABX00162 p20](https://docs.arduino.cc/resources/schematics/ABX00162-schematics.pdf#page=20) |
| UNO Q after D2802 | C2810 and C2811 series 22 µF each, plus C2812 0.1 µF in parallel, 11.1 µF nominal | [ABX00162 p22](https://docs.arduino.cc/resources/schematics/ABX00162-schematics.pdf#page=22) |
| Media Carrier | DC_IN pass-through, no additional intentional bank identified | [ASX00083 pp1–3](https://docs.arduino.cc/resources/schematics/ASX00083-schematics.pdf) |
| Panel51 BUCK_IN | 47 µF C51 behind F51 and D51, plus unknown module capacitance | KiCad and [5267](https://www.pololu.com/product/5267/resources) |
| RAW5, LCD5 | C52 1 µF before U52, C54 1 µF after U52 plus unknown LCD load | KiCad and [display](https://www.waveshare.com/wiki/5-DSI-TOUCH-A) |

C53 is 47 nF on SLEW. The 470 µF LCD assumption and 148 µF historical
H_OUT lump are stress inputs. No direct equivalence across diodes or converters
is implied. Confirm board revisions, biased charge, ESR, lead inductance and
the Pololu and LCD banks. Separate the display and compute currents. The split
model uses idealized diode knees and series slopes, a constant-power demand,
an assumed 80% panel conversion efficiency and a full 1 A display load even
before the simulated charging interval. It omits detailed U51 output startup,
C52 charging and converter control loops.

At 25 W compute, the previous efficiency assumption is 90% from J206 through
D2802 and the converter. With diode loss counted separately, 90% converter
efficiency violates the head and total limits. Under the high-capacitance
sensitivity, 93.5% misses and 93.6% meets the current reserve. These are
conditional tests. Measure input/output energy and instantaneous current on
the same timebase, including the 4.95 A release and 5.22 A motor condition.
The test requires at least 21.3358 mA guard, at most 12 A total and loaded
endpoint voltage at least 10.8 V including uncertainty.

## Thermal limits and bench evidence required

Use [TI Rev C §§6.3–6.5 and Fig 8-3](https://www.ti.com/lit/ds/symlink/tps25947.pdf).
125 °C is the recommended junction limit. Typical 154 °C shutdown is a fault.
Both quoted thermal resistances are four-layer results. Panel51 is two-layer.
At 5.1 V, 1 A and 565.2 µF assumed, linear rise gives average switch power
equal to half the initial drop times current. A 310.72 ms slow ramp deposits
0.800 J. Starting at 85 °C, a constant 5.147 W bounding pulse requires
transient thermal impedance ≤7.77 K/W at that duration. This sufficient bound
does not establish the actual junction temperature.

On a protected, current-limited low-voltage bench, capture RAW5, LCD5, U52
current, local air and package temperature at cold and hot starts, repeated
starts and OV recovery. Integrate (RAW5 − LCD5) × current. Measure the actual
ramp and the initial temperature for each restart. Establish a calibrated
junction estimate or validated transient thermal response including uncertainty.
Do not equate a package surface reading to junction temperature. Require
junction temperature ≤125 °C, no trip or dropout and correct display reset.
Keep hardware acceptance open pending those traces and the branch measurements.
