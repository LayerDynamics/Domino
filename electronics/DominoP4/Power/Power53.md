# Motor51 protection revision P53

Engineering candidate. Leave motor power disconnected. This revision supersedes the Motor51 path in [P52](Power52.md) and retains its [terminal schedule](Power52.csv), Startup51 and mounting locations. P51 and P52 electrical calculations describe the earlier circuit.

## Follow the power path

1. K701 connects the fused input to SW12. R715 is in series with C702 only. It damps the charging pulse without carrying converter load. U702 remains responsible for ramping BUCK. Check SW12 at the U702 pins during contact bounce and interruption because the resistor changes the bypass impedance.
2. U701 regulates MOTOR upstream of the new switch. Keep its sense divider upstream so shutdown never opens the feedback loop. C706–C709 are rated 25 V. Check effective capacitance under bias and converter stability.
3. [U701 PG](https://www.ti.com/lit/ds/symlink/tpsm63610.pdf) sinks the R714/R716 divider until regulation. Only a released PG and a valid voltage window allow [U704](https://www.ti.com/lit/ds/symlink/tps25981.pdf) to ramp OUT5 into J703.2. TP701 now carries a divided enable voltage. Use a high impedance probe. An open drain trace can mimic good. The gate controls supply delivery, leaving servo data independent. Do not drive the data line into unpowered actuators.
4. R717/R718 monitor raw MOTOR independently of feedback and PG. U704 opens on overvoltage even if PG stays high. [U705](https://www.ti.com/lit/ds/symlink/tlv431.pdf) limits the sense voltage through R720/R721. It cannot absorb motor energy. D702 handles negative excursions. Verify reverse current, regeneration, automatic re-enable below the falling threshold and effects of a welded switch independently. The L suffix does not guarantee manual reset after OVLO.

## Component and fault checks

A fixed series resistor in the main feed would consume the motor drop budget. A resettable fuse alone cannot gate startup or detect a high regulator output. The added switch and shunt share the existing board and terminals. Allow for switch heating and extra assembly cost. No installed quote or stock guarantee is assumed.

R715 candidate is a 4.7 Ω ±1% Vishay CRCW1206-HP pulse resistor. At 12.66 V and 1.2 µF the ideal zero-source-resistance step gives at most 2.721 A and 34.46 W initial at 4.653 Ω, with 96.17 µJ per full charge and less than 5.70 µs RC time constant over tolerance. These bounds apply to that branch only. Compare measured pulse width, repetition, peak voltage and average dissipation to [Vishay 20115, pages 4–6](https://www.vishay.com/docs/20115/crcwhp.pdf). Include discharge and bounce. Recheck the pulse rating for substitutions.

Use an instrumented dummy load before the servo harness. Record simultaneous SW12, BUCK, MOTOR, TP701, OUT5, remote J101 voltage and current. Verify no premature output with PG held low, then normal ramp, brownout and restart. Test independent overvoltage detection with a controlled current-limited source and the converter isolated. Capture peak voltage and cutoff delay at both ends under minimum and maximum load capacitance. The published typical response is not a peak guarantee. Reject excursions beyond the load rating. Repeat hot 4.41 A motor plus 1.5 A audio with aged contacts and verify at least 4.850 V at J101. Retain the P52 filled-via, stencil, fuse, termination and full harness checks.

## Conditions behind the model

C711 uses [TDK C3216X7R1E475K160AC](https://product.tdk.com/info/en/documents/chara_sheet/c3216x7r1e475k160ac.pdf), 4.7 µF 25 V X7R. The reflow lands are 1.0 × 1.6 mm with a 2.0 mm gap. A preliminary additive allowance of 10% each for bias and tolerance and 15% for temperature leaves 3.055 µF. Verify at least 2.2 µF effective after aging, ripple, bias and temperature. The generic nominal STEP is not a tolerance model.

The 4.88252 V low-rail case assumes 8.4 mΩ switch and 24 mΩ total remaining path. At 4.41 A only about 7.37 mΩ additional resistance would consume the remaining margin. Include PCB copper and every connection in the measured loop. A 50 mΩ path misses the minimum. PG deassertion isolates the source but leaves stored output charge.

With PG stuck high the modeled 1.2 µs disconnect and 2.2 µF effective local capacitance keep the remote rail below 6 V in the reference case. At 5 µs, 50 mΩ and 10 nH the unbounded source model exceeds 6 V remotely. Assuming ideal upstream clipping changes that result. Do not credit a guaranteed cutoff time, a guaranteed source impedance or a certified safe operating area from these sensitivity runs. Reproduce with the retained fault controls below.

## Rebuild

Use the saved Power52.FCStd and its sibling checks directory as the reference. Choose a fresh output path beneath ~/.domino. The strict static check also reports inherited intersections. Inspect its exit independently from the motion and baseline comparisons.

```sh
python3 -B tools/p4-power53-rails.py --out "$OUT-rails"
python3 -B tools/p4-power52.py "$POWER52" "$OUT" --refresh
```

FreeCAD replaces fitted STEP populations, checks existing mounts and terminal gauge volumes, saves Power53.FCStd separately and reopens it. The model retains nominal packages and short entry gauges. No physical harness qualification follows from a CAD pass.

## Reading the clearance results

The ordinary motion check uses the full fitted Motor51 assembly for collision tests. Its selected 20 distances per pose refer to older chassis interfaces. They cannot establish clearance for the new protection components.

The refresh command also exports each of the 13 additions from the current KiCad board. It checks the occupied volume of every exported solid against the reopened Motor51 compound, including D702’s marking. The diode marking and body overlap in the isolated library model. Their union preserves the occupied shape and both leads. A different overlap requires reinspection.

The supplementary clearance pass uses each revision’s own motion log, verifies its assembly hash and reconstructs the moving geometry at the logged wrist coordinates. It reports distances to rigid parts, springs and modeled flexible leads. Motor51 is the entire board. Entry is the conductor entry gauge. Added is the nearest member of the C710–C712, D702, R715–R721 and U704–U705 group. Read motor-comparison.csv for the minimum distance and nearest moving part at every pose. The Added rows intentionally have no P52 value. Fixed-neighbor distances for each addition are in new/results.log. The checks do not certify intermediate angles, tolerance extremes or actual wiring.
