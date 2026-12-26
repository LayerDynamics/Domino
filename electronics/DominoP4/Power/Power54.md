# Motor51 E — failed-high protection

Design trial. Keep the motor disconnected pending fault-injection qualification. Revision B's output isolation alone allowed 9.914 V at J703 and 6.645 V at J101 in the stored-energy case. The design limit at both load endpoints is strictly below 6 V. U701's failed raw rail and the switching node ahead of L701 are outside that protected domain.

## Circuit

The original relay input, R715 pulse path, U701 power-good interlock, independent U704 overvoltage cutoff and U705 divider clamp remain. From U704 pin 6, L701 limits the rate of rise of load current. D703 returns current from the load end of L701 to its switch end during turnoff. D702 catches negative excursions. C715 and C716 bypass the switch node. C711 and the two polymer capacitors C713 and C714 sit on the J703 side. C717 through C720 augment the raw supply capacitance. Check polarized capacitor orientation before energizing.

The [Vishay inductor](https://www.vishay.com/docs/34192/ihlp-4040dz-11.pdf) must be evaluated at pulse current and temperature. The [TPS25981 datasheet](https://www.ti.com/lit/ds/symlink/tps25981.pdf) specifies a typical response to the beginning of voltage fall. The simulated 5 µs delay is a test assumption, without a guaranteed worst-case cutoff time. The [TPSM63610](https://www.ti.com/lit/ds/symlink/tpsm63610.pdf) needs startup and loop stability checks with the increased capacitance. Measure the installed capacitance under bias and the resistance of both conductors, terminations and board copper at temperature.

## Current divider and protection screen

The [Motor51 build requirements](Motor51/README.md) specify the 68.1 kΩ and 16.0 kΩ feedback pair, wire limits and finished copper. Keep the drive disabled until qualified. At 5.22 A, the low-capacitance case reaches 4.88327 V with 12 mΩ of board resistance and a 24 mΩ pair. At 4.41 A the original 50 mΩ sensitivity now gives 4.87501 V. The prior divider at the same 50 mΩ gives 4.84979 V. The new 60 mΩ negative control gives 4.83091 V.

| Protection measurement | Modeled result | Screen |
|---|---:|---:|
| High-corner U701 startup current | 1.35764 A | <1.36 A |
| High-corner raw ramp | 5.34715 V | <5.39 V |
| Maximum J703 at fast cutoff | 5.91195 V | <6 V |
| Maximum J101 at release | 5.53165 V | <6 V |

The two endpoint maxima occur in different tests. The 2.36 mA startup allowance and 42.85 mV ramp allowance are particularly sensitive to component variation. Repeat the measurements at temperature and bias. The failed-high sweep uses a 5 µs assumed protection delay. Its modeled internal switch node reached 10.0322 V and freewheel current reached 43.99 A. Verify actual delay, energy absorption, component pulse ratings and reverse conduction before approval.

## Historical E results before the divider change

C711 is now [TDK C3216X5R1E476M160AC](https://product.tdk.com/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c3216x5r1e476m160ac_20190710.pdf). Its X5R rating limits the part to 85 °C. The typical DC bias curve does not guarantee installed capacitance. Qualify at least 6 µF effective through temperature, tolerance and aging. C710 is 2.2 nF C0G with a required tolerance of 5% or tighter. Use the measured startup interval before enabling demand. The ramp model spans 1.88–8.76 ms after enable, plus unspecified latency.

| Test | J703 | J101 |
|---|---:|---:|
| B stored input, 50 mΩ, 10 nH, 5 µs delay | 9.91417 V | 6.64463 V |
| E same source and delay | 5.73464 V | 5.42822 V |
| E maxima across protected cases, at different corners | 5.87429 V | 5.49687 V |

Revision C exceeded 6 V with combined C711 bias loss, low inductance and low polymer ESR. The solver retains those failures as controls. The D series of combined cases tests the new capacitor with 2 and 4 nH aggregate ESL and 100, 200 and 500 ns fall times. D failed cold charging at 4.43236 A. E reduces modeled charging to 3.62648 A in that case. The 4.41 A demand case with 36 mΩ budget reaches 4.88303 V minimum. A deliberately excessive 50 mΩ loop drops below the floor at 4.8372 V. Holding the 4.955 A transient indefinitely also fails motor input and audio limits. The rated case passes. Measure actual peak duration and simultaneous supply droop.

Internal switch output reaches 10.025 V. The modeled freewheel pulse reaches 44.2 A. Verify actual switch response, diode pulse capability, commutation, return inductance and temperature. The inductor and polymer parts use maximum drawing envelopes, including the [Panasonic package](https://industrial.panasonic.com/cdbs/www-data/pdf/AAA8000/AAA8000C36.pdf). The calculation uses simplified device models and lumped parasitics.

## Reproduction

From the repository root, set OUT to a private output directory under ~/.domino and run the current checks.

```sh
python3 -B tools/p4-power54-rails.py --out "$OUT/rails"
python3 -B electronics/DominoP4/Power/Startup51/qualify.py --baseline --out "$OUT/startup"
python3 -B tools/p4.py run routed --force
python3 -B tools/p4.py run integrated --force
```

The mechanical target is the saved mechanical/domino-p4-electronics.FCStd. Confirm the installed board comparison, all 61 poses, static audit, layout, service, print parity and cable checks for that revision.

## Bench boundary

Use a protected dummy load and a separately validated injection fixture. Capture the raw rail, PG, OVLO, U704 output, inductor current, J703 and J101 simultaneously. Check loaded start, release, regeneration, repeated faults, recovery, hot contacts and minimum effective capacitance. Reject any measured endpoint reaching 6 V including uncertainty, any loaded dip below 4.850 V, or a component stress beyond its rating. A shorted disconnect or missing bulk capacitor can defeat this protection. The tests do not establish fault survival or physical release.
