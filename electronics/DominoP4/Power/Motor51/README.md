# Motor51 • candidate electrical design, keep disconnected

## FM independent input and 5.22 A motor-load design

J702.2 receives the independently fused 12 V motor branch FM from supply J3. J702.1 requires its own full-current return to J3. The torso F501 feed cannot supply the motor branch. J701 carries the isolated command. K701 contacts 11–14 and the separately enabled U702 remain in series. The load path passes through U704 and L701 to J703.2. A closed K701 alone must never sustain drive after disable.

The 5.22 A case applies to the converter output. The input current depends on voltage, losses and load. The fitted 0.1% resistors implement the following screening values.

| Function | Values | Nominal | Modeled interval |
|---|---|---:|---:|
| [U702 input limit](https://www.ti.com/lit/ds/symlink/tps25947.pdf) | R707 953 Ω | 3.498 A | 3.145–3.852 A |
| [U704 output limit](https://www.ti.com/lit/ds/symlink/tps25981.pdf) | R719 976 Ω | 6.747 A | 6.066–7.429 A |
| [U701 feedback](https://www.ti.com/lit/ds/symlink/tpsm63610.pdf) | R712 68.1 kΩ, R713 16.0 kΩ | 5.25625 V | Verify at J703 and J101 under load |

The current intervals assume ±10% limit variation plus ±0.1% resistance tolerance. Confirm actual trip limits, thermal derating, FM fuse coordination, hot wiring losses, failed-high response and welded-contact shutdown on hardware before use. R717 remains 3.60 kΩ. Fit C710 with 2.2 nF C0G ±5% and C711 with the specified 47 µF X5R. See [Power54](../Power54.md) for the bench limits.

## Output path requirements

Retain a finished thickness of 1.6 mm. Require 70/35/35/70 µm finished copper or an equivalent implementation verified to stay within **12 mΩ hot** for the complete PCB path. The layout itself does not guarantee this. Confirm finished thicknesses, via plating, etch allowances and fabrication capability with the supplier before release. Require measured hot drop across both PCB legs of at most 62.64 mV at 5.22 A, excluding components modeled separately.

A grid estimate of the routed geometry (0.075 mm pitch, 20 µm via wall, 0.0213 Ω·mm²/m) gives 9.93 mΩ for that construction, 13.52 mΩ at 35 µm throughout and 18.31 mΩ at 35/18/18/35 µm. These are planning estimates. The two lighter options exceed the design allocation.

J703 to J101 uses a 24 mΩ hot pair budget. The fitted paths and terminal entries total 330.322 mm. Allow 80 mm more across both conductors. At 26 mΩ/m hot this requires 10.67 mΩ plus 12 mΩ for four terminations. Confirm the actual cut lengths, retained slack, end terminations and hot resistance. The model charges the entire 24 mΩ.

At 5.22 A, the previous 71.5/16.9 kΩ divider produced 4.85805 V in the minimum-capacitance case. The revised divider gives 4.88327 V with the same 12 mΩ PCB and 24 mΩ pair. At 18.31 mΩ PCB resistance it gives 4.86177 V. The 20 mΩ stress case leaves only 2.95 mV. The 21 mΩ loss control falls to 4.84773 V. Do not use the stress cases as fabrication limits.

## Historical 51 • B routed protection revision

The 48 × 32 mm design retains J701–J703 and both M2 mounts. R715 (4.7 Ω pulse rated, 1%) limits the charge current into C702 only. The 12.66 V ideal step upper bound for this branch with a discharged capacitor and minimum resistor is 2.721 A. Contact bounce, wiring inductance and parasitic current still require measurement. Confirm damping and peak IN voltage at U702 because R715 changes the input bypass impedance. Do not bridge R715 with an unchecked low-ESR capacitor.

U701 generates the internal MOTOR rail. Its open-drain RESET pin pulls the PG divider R714/R716 low until the regulator reports valid power. PG directly controls the EN/UVLO pin of [U704](https://www.ti.com/lit/ds/symlink/tps25981.pdf). Only OUT5 downstream of U704 reaches J703.2. Use a high-impedance probe at TP701. This gate removes motor power when PG falls. It does not gate the separate serial data line.

R717/R718 sense the raw rail independently at U704 EN/OVLO. [U705](https://www.ti.com/lit/ds/symlink/tlv431a.pdf) and R720/R721 limit the divider voltage under sustained overvoltage. The nominal OVLO trip near 5.42 V includes the parallel divider load. Check the transient response, recovery hysteresis and chatter under a failed converter. OVLO can recover without a manual reset. D702 clamps negative excursions only. C706–C709 are 25 V design targets and C711 uses the TDK C3216X7R1E475K160AC land pattern. Confirm effective capacitance, production fit, thermal path and residual backfeed before power-up.

## Historical P51 comparison

The following command and circuit notes describe the original comparison, which predates the U704 output disconnect. Use the P53 integrated rail checks for this revision. Run from the project root with ngspice and Python 3.10+.

```sh
python3 -B electronics/DominoP4/Power/Motor51/check.py "$HOME/.domino/motor51"
```

The original J10 motor feed has 100 mΩ in the aged relay alone, losing 441 mV at 4.41 A. Improving wire gauge alone cannot recover a 150 mV budget. A shared higher 5 V setting raises the amplifier and relay rails, and a fixed 5 V converter with ±4% tolerance fails 4.85 V even unloaded at its lower limit. Keep the original buck for control and audio. Regulate motor voltage locally downstream of the switching losses. This adds a module, cutoff relay, protection and harness. Reserve 48 × 32 × 18 mm as a preliminary layout allowance only. Cost, actual routed area, cable availability, heat sinking and independent review remain open.

### Historical changes to the electrical path

* Keep the complete J504 / CutLoop / RC03 5 V circuit. Never apply 12 V to RC03, its sense divider, TTL pull-up or relay coils. Remove the two J10 to J101 power wires. RC03 J10.2 → K701 5 V coil, J10.1 → coil return. D701 SS34 cathode on J10.2, anode on J10.1. Use the same G2RL-1-E-DC5 relay family as K1. Keep this return isolated from the motor module's negative rail at the load. Use an isolated permissive controlled by the coil voltage for the eFuse enable. The low-current J10 pair must never become a parallel motor return.
* Split the existing F501-protected J502.1 feed ahead of the original converter into K701 COM, NO → Startup51 motor TPS259470L IN, OUT → U701 VIN. J502.2 supplies a dedicated full-rated return to U701 PGND. Do not double-land wires on a terminal without approval for both conductors. Retain J8.2 data only. J105.1 and J8.1 cable positions stay empty. R9/R10 now monitor the **command**. Add independent isolated actual output supervision before claiming a healthy motor supply.
* U701 [TPSM63610 RDF](https://www.ti.com/lit/ds/symlink/tpsm63610.pdf), 7.5 × 6.5 mm module, 8 A. Pins 1/18 VIN, 19/20 PGND, 7/11/21/22 AGND tied to PGND, pins 9/10 VOUT to J101.2, PGND to J101.1. Pin 8 FB between 100 kΩ from VOUT and 24.3 kΩ to AGND, 0.1% total ratio-leg budget including temperature. Nominal 5.1152 V. Use 15.8 kΩ RT, FPWM, VLDOIN from output, SPSP grounded. Pin 17 EN divider 61.9 kΩ from protected VIN and 10 kΩ to ground, held low through the eFuse's AUXOFF during startup. Verify actual rising threshold across 1.0–1.365 V EN variation. Interlock actuator commands until PG is asserted. Fixed soft start 1.6–2.7 ms to 90%. Allocate 100 µF maximum input and 4 × 47 µF nominal local output in addition to J101 bulk. Check the combined capacitance and ESR against TI stability guidance before layout. Use TI reference application and input-loop layout in sections 8–10.
* [XL330-M288-T](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/) range 3.7–6 V, 5 V recommended. Maintain 4.850 V project minimum. The 5.22 A case is sensitivity at the published 6 V stall current, not expected draw at 5.115 V.

### Historical comparison boundaries

check.py binds to the original stack and shifts stop and load stimuli by 25 ms so both rails are fully started under the candidate sequencing assumption. It retains the original 4.41 A plus 1.5 A load, 11.34 V trough, 120 mΩ supply pair, 5/20/100 mΩ K1 sweep, adapter-off, held reset, inhibit, stop and separate audio tests. The candidate averages conversion power at 85% efficiency, includes 100 mΩ K701 and 50 mΩ eFuse allowances, 20 mΩ branch feed, 4 mΩ regulation slope and 12 mΩ per output leg. Fit the latter including connector contacts, copper, returns and hot wiring. A 25 mΩ per leg control must fail. Feedback corners use ±1.5%, resistor extremes and 50 nA FB bias sensitivity. No switching ripple, regenerative braking, actual soft-start sequencing or nonlinear current limit are inferred. The calculated instantaneous source collapse upon disable artificially sinks charge. Do not infer a real stop time or residual voltage. Verify discharge, braking energy, cutoff with welded contacts, output overvoltage on converter failure, return-open and TTL faults, thermal derating, F501 coordination and startup on hardware. The routed successor is described above. The fitted harness remains unqualified.
