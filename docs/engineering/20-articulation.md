# DMO-20 · R5 guided lift and spherical head joint

Home (archived domino-r5-home.step) · Looking (archived domino-r5-look.step) · Sleep (archived domino-r5-sleep.step)

![R5 rotated and nested shells, without display or electronics](domino-r5.png)

## Inspect a move

In Robotics → Motion Sequences → R5 · Guided lift and head rotation, press **Preview R5 motion**. Drag the slider to 720 ms for neutral orientation, then 740 ms for the first 0.25 mm of descent. The example ends at 3,760 ms. Set end pitch to 1° with 38 mm drop and confirm rejection. Return end drop to zero and retry. The separate two-link comparison is a legacy concept.

The browser invokes the Rust desktop and the C++ planner with C limit checks. Both CLI and browser preview use ideal feedback, inactive switches and 20 ms steps. The separate CLI runs on UNO Q Linux or the host. No output pins are requested. Time is planned time. Real tracking requires sensors, calibrated offsets and actuator control.

## Geometry

The pivot is at (15, 14, 131) mm at full extension. Apply pitch around X, roll around Y then yaw around Z, about that point. Front is negative Y. Drop is positive downward. The nominal command envelope is ±9° pitch, ±7° roll, absolute pitch plus absolute roll ≤10°, and ±18° yaw. These are provisional software limits. Rotation requires full extension. The controller centers before retracting and raises before turning. There is no independent forward translation.

Each exported assembly has 17 separate solids. The Ø27 spherical end sits in a Ø27.9 cavity. The Ø21 shoulder passes through the lower seat opening and rests on the slide at Z 112. An offset Ø2 dowel passes through the slide and stud beside the Ø7 wire passage. The Ø4 guide pin runs in a 4.6 × 42.8 slot with 3.6 mm above it. Axial slack is 0.4 mm per end beyond commanded travel. CAD checks include axial displacements, key interference, insertion gauges, the full neutral stroke envelope and sampled angles. They do not verify every angular combination or a complete tool-access sequence.

**Unpowered study only.** The dowel and guide pin still need retention, the guide needs an anchor and the cap needs fasteners. Verify a strain-relieved cable bundle including display connectors. Add lift restraint on power loss, independent joint drives, sensing, pinch protection and physical stops before powered trials. No hardware is selected for purchase.

## Load and electrical sizing

The [Rust tool](../../electronics/sizing.rs) reads [CAD volumes and centroids](../../mechanical/r5-load.csv). Example assumptions are effective printed density 1.1 g/cm³, 150 g display at its bounding-box centre, steel dowel at 7.85 g/cm³, equal 1.47 A peak per axis and a separate 5 V motor rail. These are scenarios. Replace with measurements including fasteners, wiring, actuator mass and assembly COM.

The example gives 399.42 g translating, 367.75 g rotating and a payload COM of (−14.38, −28.89, 41.21) mm relative to the pivot. Twice gravity gives 7.837 N lift and a conservative tilt requirement of 0.2845 N·m using horizontal radius plus absolute Z times sin(10°). This excludes friction and acceleration. The earlier 0.104 N·m allowance fails. Four concurrent peaks total 5.88 A, leaving 25.51 mΩ maximum round-trip resistance at 150 mV drop. A 50 mΩ loop loses 294 mV. A 20 mΩ loop loses 117.6 mV. This does not size protection, account for inrush or qualify any rail.

## Reproduce

Use the vendor STEP revisions from [DMO-19](19-body.md). Set OUT and CARGO_TARGET_DIR to external build locations.

```sh
tools/build-pivot.sh "$UNO_STEP" "$LCD_STEP" "$OUT"
cmp "$OUT/r5-load.csv" mechanical/r5-load.csv
tools/build-head.sh "$OUT"
"$OUT/head-path" 0 6 -4 18 38 0 0 0
adb -s "$ANDROID_SERIAL" shell '~/domino/domino-head-path 38 0 0 0 0 6 -4 18'
cargo run --locked --bin domino-sizing -- 1.1 150 .104 1.47 5 50
```

The last command should exit 2 for inadequate torque, current and voltage-drop margins. Inputs are effective density, screen mass, working torque, per-axis peak current, available current and loop milliohms. After changing geometry, review the regenerated CSV before updating the checked-in inputs. Run ./verify.sh for host regressions and node tests/lift.cjs with playwright-core and the desktop running for live browser checks.
