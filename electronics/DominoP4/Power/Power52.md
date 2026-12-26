# P52 motor and startup boards

Historical revision. Use [P53](Power53.md) for Motor51 revision B, its protected outputs and current rebuild commands.

Engineering integration variant. Keep unpowered. The original Power, HeadFeed and RC03 harness tables describe the earlier build. [Power52.csv](Power52.csv) replaces the seven pairs in this variant. It does not authorize rework of the earlier hardware.

## Terminations

All seven TE 282834-2 screw terminals have pin 1 return and pin 2 positive. Read the reference, function and polarity at the terminal. J803 and J804 are oriented opposite the corresponding head terminals. The return on J701 belongs only to the isolated command. Do not bridge it to either load return. Keep J7 fault-only and the J8 to J105 signal link data-only. Use a rated distribution junction at J502, with one conductor per clamp.

| Board | Port | Function |
|---|---|---|
| Motor51 | J701 | Switched RC03 J10 5 V coil and isolated enable command |
| Motor51 | J702 | FM protected 12 V motor input |
| Motor51 | J703 | Local regulated motor pair to J101, nominal 5.115 V |
| Startup51 | J801 → J802 | FH and Split.RET_H to S51 and S52 head distribution |
| Startup51 | J803 → J804 | F501 protected feed to J414 audio and control converter |

The two 12 V channels use independent TPS259470L input stages. Each AUXOFF controls a downstream TPS22811L switch. The channels retain separate returns. The motor relay switches upstream of the motor eFuse. U703 and Q701 provide the secondary inhibit. TP701 exposes power good. External enforcement of motor command delay still needs qualification. Do not assume a power-good pad inhibits a servo.

## Mechanical integration

Motor51 occupies 48 × 32 mm with substrate bottom at Z16. Its lower-left corner is X−52, Y−40. Startup51 occupies 32 × 24 mm at Z21, X−70.5, Y39. The model uses nominal bonded bosses and two M2 × 6 screws per board. Verify the adhesive system, retention, thread depth, vibration and assembly sequence with real parts. Assemble these boards before the upper trays. A local 22 mm driver path does not prove access from outside a fully assembled robot.

FreeCAD uses KiCad STEP assemblies, including nominal package models. The wire entry solids reserve a 10 mm length of 2.4 mm diameter jacket and a short conductor through each opening. Existing comparison looms remain in place. The model does not represent a newly terminated 14-conductor harness. The panel converter is still a separate P51 reservation. No change to the exterior, software or running sketch is required for this study.

## Reproduction

Run from the repository root. Use a new output folder under ~/.domino. The source is the keyed P51 study and its sibling checks directory.

```sh
python3 -B tools/p4.py review --board Motor51 --strict --architecture
python3 -B tools/p4.py review --board Startup51 --strict --architecture
python3 -B tools/p4-power52-rails.py
python3 -B tools/p4-power52.py "$P51_STUDY/Power51.FCStd" "$HOME/.domino/p52-$(date +%s)"
```

Use --export-only on the last command to run the KiCad and interconnect checks alone. A full run preserves the strict static result even when all three legacy intersections match. Check the final clearance comparison and each individual result.

## Qualification boundaries

1. Check the motor converter thermal footprint against the [TI package drawing](https://www.ti.com/lit/ds/symlink/tpsm63610.pdf). Eight 0.20 mm drills in the paste lands require an explicit filled and capped via process and stencil review before release. Confirm stackup, current density, loop stability, effective capacitance, hot copper and contact losses. Tent silkscreen-adjacent vias on both faces.
2. The current model budgets 90 mΩ hot head wiring, 110 mΩ torso and 24 mΩ motor output pair. These are design targets. Verify with four-wire measurements. Confirm the actual load onset with the [input eFuse](https://www.ti.com/lit/ds/symlink/tps25947.pdf) and [load switch](https://www.ti.com/lit/ds/symlink/tps22811.pdf). The model does not establish cold-plug or hot-restart safety.
3. Measure the pre-eFuse C702 capacitor pulse at K701 make. A sub-microsecond edge can draw a short pulse above the budget. Check contact bounce, source foldback, fault energy, thermal limits, fuse curves, welded cutoff, open returns and braking discharge on instrumented dummy loads. The buck has no independent output disconnect for a failed-high converter. Resolve this fault path before connecting servos.
4. The design BOM reconciles reference, value and footprint. It is not an approved procurement list. Confirm package drawings, cable retention, supply tolerances and actual populated fit before promotion.
