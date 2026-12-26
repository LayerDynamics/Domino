# Domino P4 hardware

The [installed board inventory](../docs/engineering/p4-board-inventory.md) governs FreeCAD installation. Open the individual KiCad projects below. The older DominoP4 hierarchy is a reference. Use the RC03 harness for this build.

| Assembly | Required projects |
|---|---|
| Control | [Module](Control/Module/Module.kicad_pro) and [Socket](Control/Socket/Socket.kicad_pro) |
| Distribution and actuation | [BP03 backplane](Backplane/Backplane.kicad_pro) and [RC03 robotics carrier](RoboticsCarrier/RoboticsCarrier.kicad_pro) |
| Robot | [Power](DominoP4/Power/Power.kicad_pro), [Torso](DominoP4/Torso/Torso.kicad_pro), [FrontPanel](DominoP4/FrontPanel/FrontPanel.kicad_pro) |
| Head | [HeadAKeyed](DominoP4/Head/OptionA/HeadAKeyed.kicad_pro), [Panel51](DominoP4/Power/Panel51/Panel51.kicad_pro) |
| Protection | [Motor51](DominoP4/Power/Motor51/Motor51.kicad_pro), [Startup51](DominoP4/Power/Startup51/Startup51.kicad_pro) |
| Internal cutoff PCB | [CutLoop](DominoP4/Power/CutLoop/CutLoop.kicad_pro) |

1. Check the [reference inventory](assembly.csv) for open selections. It includes mechanical features and does not constitute an order list.
2. Inspect the [installed base](../mechanical/domino-p4-electronics.FCStd) and historical station fixture (archived CutLoopStation.FCStd) against [clearance assumptions](../mechanical/p4-electronics/README.md).
3. Follow the [wiring notes](DominoP4/README.md), [RC03 loom](DominoP4/Power/rc03.csv) and [station panel](DominoP4/Power/CutLoop/panel.csv). Do not install a parallel data ground or bypass the cutoff.
4. Review the [ngspice bench](spice/README.md) before building. All five power-path PCBs (`Power`, `CutLoop`, `RoboticsCarrier`, `Backplane`, `Torso`) specify 2 oz (`0.07 mm`) outer copper, both series motor-cutoff relays (`CUT01 K601` and `RC03 K1`) use 16 A `G2RL-1-E-DC5` mechanical SPDT relays (`~8 mΩ` each) with `SS34` flyback clamping (`CUT01 D604`, `RC03 D1`/`D2`), and `BP03` includes `LM74700` + `BSC028N06LS3` ideal-diode backfeed protection and `D1` (`SMBJ5.0A`). Verify physical loaded rail drop and stop-circuit timing on the bench before full-load commissioning.
