# Historical direct-drive electrical bench

The stack.cir deck preserves the pre-Motor51 fault regression. Its motor voltages do not describe the active assembly. For the installed topology run [check_connectors.sh](../DominoP4/check_connectors.sh) with DOMINO_CHECK_DIR set to a private directory. This checks the KiCad pin paths and relay states. The [Power54 rail study](../../tools/p4-power54-rails.py) separately models transients.

Run the native [stack.cir](stack.cir) deck in ngspice 47 from the repository root.

```sh
ngspice -n -b electronics/spice/stack.cir
```

For interactive plots start `ngspice -n electronics/spice/stack.cir`, then use
`setplot tran2` and `plot v(local5) v(audio) v(j503)`. The second transient uses 20 mΩ for K1. Inspect `plot v(gate) v(sense) v(local5)` for the fault-loop opening at 13 ms. The model uses synthetic contact delays. The 13 ms event is a logical stimulus, not a measured trip time.

## Model boundary

This hand-mapped circuit covers rails and the relay command. Run the KiCad parity and wiring checks in [Backplane](../Backplane/README.md) and [P4](../DominoP4/README.md) before using it after a revision. A changed schematic does not automatically change this deck.

| Physical path | Electrical representation |
|---|---|
| P4 Power J501–J502, external Pololu 2866, J503 | 12 V adapter, series lead and fuse, average 85% conversion efficiency, input-dependent 5 V source (assumed 1.5 V dropout and linear enable ramp over 5–5.5 V input) with 8 mΩ output impedance |
| F502 → J504 → J411/J412 → CUT (`K601` `G2RL-1-E-DC5`) → RC03 J9 → `K1` (`G2RL-1-E-DC5`) → J10 → Torso J101 | Assumed 10, 20, 8 mΩ for fuse, loom and closed cutoff respectively, plus `D604` (`SS34`) and `D1` (`SS34`) output flyback clamps. RC03 positive copper 7.89 squares on 2 oz (`246 µΩ/square`) outer copper. `K1` (`G2RL-1-E-DC5` nominal 8 mΩ) contact sweep 5, 20, 100 mΩ. Final pair 6 mΩ per conductor and 500 nH. Earlier loop losses remain lumped |
| Torso `C101`–`C103`, J102–104 | 470 µF (`60 mΩ` ESR) plus 10 µF (`C102`) and 100 nF (`C103`) ceramic bypass, three simultaneous 1.47 A pulses for 5 ms, artificial foldback below 2 V |
| Head F503 → J505 → J13 → J205 | 25 mΩ fuse plus 60 mΩ loop, 1.5 A audio load assumption |
| BP03 J6 → `F1`/`F2` (1 A / 3 A baseline) → `U1`/`U2` (`LM74700`) + `Q1`/`Q2` (`BSC028N06LS3`) → J7/J8 | Independent 5 V source with assumed 50 mΩ feed and 50 mΩ per fuse on 2 oz outer copper (`246 µΩ/square`). Three nominal 10 µF capacitors (`C1`–`C3`). J7 250 mA and J8 250 mA to 1 A are test loads only |
| Pico 2 → Module → Socket → BP J1/J3 → RC J1 | USB-powered Pico, simplified regulated VCTRL with assumed 100 mΩ distribution and 400 nF bypass. Keep J7 separate from USB. No System input compatibility is assumed |
| RC J7, U3, `Q1` (`AO3400A`), `K1` (`G2RL-1-E-DC5`), `D2` (`SS34`), R9/R10 | Fault contact, logical minimum of enable and permit, ideal switch, 63 Ω DC coil load with `D2` flyback clamp, real divider values. U4 input voltage is measured, no IC threshold guarantee |

The [ROBOTIS XL330-M288](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/) stall figure is a stress input at 5 V. The [D24V90F5](https://www.pololu.com/product/2866) efficiency varies with operating point. Both series power relays (`CUT01 K601` and `RC03 K1`) use the 16 A Omron `G2RL-1-E-DC5` (63 Ω coil, ~8 mΩ nominal contact resistance). The assumed sheet resistance of 246 µΩ/square represents 2 oz (70 µm) outer copper at room temperature across all five power-path PCBs (`Power`, `CutLoop`, `RoboticsCarrier`, `Backplane`, `Torso`). Recalculate path lengths with [geometry.py](../Backplane/geometry.py). The BP shared feed is 8.05 mm and exclusive positive lengths are 15.118 and 12.435 mm at 3.2 mm width.

### CutLoop station

The deck follows the [CutLoop schematic](../DominoP4/Power/CutLoop/CutLoop.kicad_sch). J604 opens at 13 ms and closes at 25 ms. J605 and J606 are complementary reset contacts. K603 enables the first reset, K602 holds RUN and closes RC03’s fault loop, and K601 (`G2RL-1-E-DC5`, 16 A SPDT, ~8 mΩ) gates the 5 V output with `D604` (`SS34`) flyback clamping. The station adds one 63 Ω `K601` coil and two [237 Ω G6K coils](https://components.omron.com/eu-en/datasheet_pdf/K106-E1.pdf). The 250 µs filters and pickup thresholds are exploratory. The model omits inductive flyback, diode recovery, bounce and mechanical transfer timing. It cannot establish reliable startup or stop operation.

Read the RUN coil voltage after STOP release. A floating open terminal can retain a voltage through model leakage. A second run holds reset from startup. The open-relay control holds the separate RC03 enable low. The final run changes resistance values only.

## Acceptance and calibration

1. Check that the open-relay control suppresses the motor rail while retaining audio. A disconnected driver, welded relay, USB ground loop or alternate supply could invalidate this ideal isolation.
2. Compare the 20 mΩ and 100 mΩ runs. At 4.41 A an extra 80 mΩ should reduce the settled servo rail by about 353 mV. A smaller step size should give substantially the same result.
3. The project drop screen allows 150 mV. Even at 5 mΩ contact resistance the baseline fails. The last run is an **unverified resistance budget** with reduced impedances, including only 3 mΩ for CUT. It is not evidence a particular switch meets that value. With 8 mΩ shared output impedance at approximately 6 A, only about 23 mΩ remains for the whole actuator loop at 4.41 A.
4. Before release obtain actual assembly resistances including contact aging, regulator response, protection curves, fault-loop timing, inrush and ground offsets. Compare predicted and measured waveforms at J503, J9, J10, J101 and J205 under matched loads. Repeat with component and temperature extremes.

Nominal runs start with supplies present. The startup current estimate ignores converter limiting and input capacitance. It cannot qualify startup, short circuits, thermal limits, switching ripple, relay timing, TTL contention, high-speed data integrity or physical safety. The cutoff path assumes a 10 mΩ closed contact before the last sensitivity run. Use the wiring checks for contact states. No physical hardware is controlled by this circuit.

## Reproduced results

The 1 and 2 µs runs agreed to five decimal places on the minimum local motor voltage. At 4.41 A motor and 1.5 A audio demand, the 5, 20 and 100 mΩ K1 runs gave 4.67617, 4.61002 and 4.25719 V respectively. Audio reached 4.82368 V. The reduced-resistance sensitivity case gave 4.86750 V at the motors. All three baseline cases miss the project target.

With the adapter set to zero the converter output fell below 1 µV. Independent logic supplies remain active. The deliberately miswired thin return carried 4.41 A when the main return opened. Omit J8.1 and J105.1 cable contacts per rc03.csv. Under the assumed data clamp with a broken return, R5 at 330 Ω reduced modeled current from 39.29 to 12.26 mA. The intact low was 0.256 V. Verify thresholds, waveform edges and injection limits on hardware before relying on this circuit.
