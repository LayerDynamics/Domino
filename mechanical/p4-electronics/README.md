# Installed P4 electronics

Open [the current FreeCAD assembly](../domino-p4-electronics.FCStd). Its [board inventory](../../docs/engineering/p4-board-inventory.md) defines the 12 required board placements. HeadAKeyed distributes audio and Panel51 powers the [DSI cassette](../p4-dsi-cassette.md). FrontPanel carries the torso controls.

Use [the protection schedule](../../electronics/DominoP4/Power/Power52.csv) with the [display branch](../../electronics/DominoP4/Power/Panel51/harness.csv). Shared J801 and J802 entries describe the same wires. Keep the assembly unpowered. J201 and J207 have no qualified harnesses. A modeled cable envelope does not establish electrical compatibility.

Run `python3 -B tools/p4.py run integrated` after a saved geometry change. The board comparison uses fresh KiCad exports, followed by checks on installed contact geometry, guide engagement, service and motion. Treat drawn or nominal models as reservations until checked against parts.
