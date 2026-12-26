# Startup51 • 12 V startup design candidate

**Do not energize.** Three independent feeds require physical source, timing, fuse and wiring qualification.

## Native board

Open [Startup51](Startup51.kicad_pro). The 32 × 24 mm PCB has 1.6 mm nominal thickness, four copper layers and two Ø2.2 mm NPTH mounting holes at (16, 2.5) and (16, 21.5) mm from the upper left. The nominal populated STEP needs 13.4 mm including the terminal tails, exceeding the first 12 mm reservation. Do not trim pins based on this number. The TE models from HeadA and local RPW bodies are drawing-based approximations. Check them against the actual parts, driver, wire entry, insulation and service travel.

| Channel | Input | Protected output | Return |
|---|---|---|---|
| Head | J801.2 from FH.out | J802.2 to S51.common | J801.1 from Split.RET_H and J802.1 to S52.common |
| Audio and control | J803.2 from J502.1 | J804.2 to J414.1 | J803.1 from J502.2 and J804.1 to J414.2 |

J502 supplies audio and control only. Positive is pin 2 on all TE 282834-2 clamps. The two channels face opposite directions. Follow the printed signs and IN/OUT labels, verify wire size and check unpowered continuity before connection. The separate returns use two split internal planes. B.Cu has six separate power pours, with paired through vias to each IC power pad. AUXOFF uses a short inner-layer path. Preserve complete tenting on both faces because some reference characters cross via locations. The first schematic section heading is close to the page border in PDF export.

The [TPS259470L](https://www.ti.com/lit/ds/symlink/tps25947.pdf) eFuses feed [TPS22811L](https://www.ti.com/lit/ds/symlink/tps22811.pdf) load switches. The 68 kΩ / 10 kΩ enable dividers reference each intermediate rail, with AUXOFF clamping EN low during the first ramp. Each second stage has 3.9 nF C0G ±5% on DVDT, OVLO and IMON grounded, DNC open and no PG feedback. Grounded IMON disables the optional startup current limit per §7.3.3.3. The upstream eFuse supplies the limit. Each branch adds 100 nF input, 1 µF intermediate and 1 µF output ceramic bypass. Specify X7R 25 V and verify effective biased capacitance. Use 0.1% resistor limits including temperature and 2.7 nF C0G ±5% at both first stages. TI RPW0010A package drawing 4221583/A defines the copper lands. Review stencil apertures, corner mask registration and board stackup with the fabricator.

Budget 120 mΩ new hot or 220 mΩ aged hot for the entire head pair including FH, contacts, terminations, copper and up to 1600 mm total conductor length. Add 45 mΩ eFuse and 8.4 mΩ load switch separately. Recheck those allocations under measured load. The head current-limit margin is narrow. Verify early converter loading, surge clamps, thermal impedance and reverse paths independently. Neither stage measures actual downstream regulator readiness. Keep the board unpowered until hardware qualification.

## Circuit and interfaces

The three split positive feeds use independent FH, FT and FM protection and separate full-size returns. See [branches.csv](branches.csv) for stage references. S51 feeds J206 and Panel51 in parallel. Motor51 takes FM through K701 and U702. Preserve the independent cutoff, flyback and control safeguards.

Each [TI TPS259470L](https://www.ti.com/lit/ds/symlink/tps25947.pdf) uses the following connections per pin table 5-1, electrical characteristics §6.5 and equations 4 and 5.

* IN 5 and OUT 6 use the listed positive nodes. GND 8 and all shunt components use the listed branch reference. Keep separate Kelvin references. Limit local unprotected bypass and account for TVS, line inductance, input bypass charging and fault energy separately.
* EN/UVLO 1 uses 75 kΩ from IN and 10 kΩ to reference for nominal 10.2 V rising. OVLO 2 uses 105 kΩ from IN and 10 kΩ to reference for nominal 13.8 V rising. Specify 0.1% resistors. U702 also requires a fail-low J10 permissive on EN independent of K701 contact state, e.g. an isolated open-drain inhibit. Do not connect J10 to a 12 V rail. Verify independent cutoff with K701 welded.
* ILM 9 to reference via the listed 0.1% resistor. ITIMER 10 open for minimum delay. DVDT 7 to reference via 2.7 nF C0G 5% for nominal 0.741 V/ms. FLT 4 is an open-drain diagnostic point. AUXOFF 3 releases at completed inrush. Pull up from the switched side only through a suitable EN divider. AUXOFF indicates input validity and initial ramp completion, not continued output health.
* U702 AUXOFF holds motor regulator EN low through the ramp. Require actual valid motor output plus 2 ms before motion commands. Prove idle behavior before commands on the selected servos. U801 and U802 drive the U803 and U804 EN pins via their respective AUXOFF outputs. This enforces order between switches. It cannot guarantee that the downstream converters will wait for the second ramp to finish.

Three controlled branches add PCB area, resistors, capacitors and heat. A common 12 V ramp alone misses the independent motor re-arm surge. A passive NTC has little hot-restart protection. Existing fuses protect wiring and lack controlled slew. The latch-off approach needs no firmware for slew but requires thermal copper, wiring and service reset verification. Cost, availability, routing, installation and exact surge clamps remain open.

## Reproduction

Run from the checkout with ngspice and Python 3. The optional baseline mode replays both original time steps including adapter removal and relay controls.

```sh
python3 -B electronics/DominoP4/Power/Startup51/qualify.py --baseline
python3 -B electronics/DominoP4/Power/Panel51/check.py --j3 11.974575 12.645425 2.3 12
```

The UHP-200-12 requires loaded envelope qualification. Require 11.88–12.66 V after common loss at the loaded DC split. Allow 2.3 mΩ maximum hot common loss at 12 A and at least 11.974575 V upstream. See the [installed harness](../HeadFeed/README.md).

The simultaneous model includes 5.22 A motor load and a 220 mΩ aged head pair. See [the guarded source and sensitivity test](../HeadFeed/README.md).

## Physical qualification still required

Record simultaneous DC trunk current, FT, FH, FM, J502, motor VIN and remote output waveforms during cold plug, hot reconnect, brownout recovery, cutoff, inhibited starts, independent motor reset and combined audio/display stalls. Check pre-switch capacitors and connector bounce. Compare peak amplitude, duration, pulse integral, switch dissipation and temperature with fuse curves, current-limit delay, eFuse safe operating area and actual supply foldback. Verify every return, source-off backfeed, welded contact, restart behavior and the 4.850 V motor minimum independently. A 4 A fuse rating is not a guaranteed trip current. The model excludes switch dynamics, source transients, hardware gating and dissipation limits. Conditional simulation leaves bench qualification open.

## Head power copper fabrication requirement

Use [the finished copper specification](head-copper.json) for the four-layer board.
Maintain 1.6 mm nominal total thickness, existing outline, drilling and electrical clearances.
Specify at least 70 µm finished outer copper and 35 µm minimum via wall,
0.27 mm minimum finished bore on the eight nominal 0.30 mm power vias,
0.27 mm minimum finished width on their nominal 0.30 mm escape traces and
1.70 mm maximum barrel length. Keep both return planes. Require fabricator
confirmation of etch compensation, annular rings, fine pad spacing, dielectric
build and final hole dimensions before ordering. Verify by microsection and
hot Kelvin test. Do not infer finished dimensions from nominal foil weight.

Panel51/check.py reads the eight arms and via pairs directly from the PCB.
At 85 °C the equal-current centerline estimate covers only traces and barrels.
The comparison uses hypothetical 35 µm foil and 20 µm plating. No original
cross-section was measured. The 9 mΩ board cap also covers pours, spreading,
return and joints. Exclude only the separately measured active switch drops
and external clamp interfaces. Verify current sharing and temperature rise.
