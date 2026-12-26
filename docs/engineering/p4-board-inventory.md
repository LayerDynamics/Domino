# Domino P4 installed PCB inventory

**Design incomplete.** Start with the [PCB and assembly gaps](p4-design-gaps.md). Resolve the J207 and J155 harnesses before bench qualification. Matching exports and clean rule checks do not establish finished hardware.

The [configuration](p4-board-inventory.json) selects the keyed Option A head with the DSI display. It lists required hardware. Use the comparison below to determine what is actually installed.

| Role | KiCad projects | Treatment |
| --- | --- | --- |
| System connectivity | DominoP4, with Field and Interfaces sheets | One electrical project, no board outline |
| Control and expansion | Backplane, RoboticsCarrier, Module, Socket | Four installed assemblies |
| Power and drive | Power, CutLoop, Startup51, Motor51, Torso | Five installed assemblies |
| User controls | FrontPanel | One installed assembly in the torso |
| Head | HeadAKeyed, Panel51, CT155 | Three required assemblies for keyed audio, protected display power and VIN sensing |

There are **13 required boards** in one configuration. Each has a matching schematic. The fourteenth project is the system schematic, which references HeadAKeyed directly. Retired layouts belong outside the checkout. Commercial modules such as UNO Q and ASX00083 have separate supplier geometry checks. FrontPanel and Panel51 serve different functions.

## Check the saved assembly

Run from the repository root after routing and CAD installation.

```sh
python3 -B tools/p4-board-inventory.py "$HOME/.domino/p4/inventory/$(date -u +%Y%m%dT%H%M%SZ)"
```

A passing run exits zero and prints `PASS P4 installed PCB inventory` with the count and the saved assembly SHA-256. A geometry match alone can coexist with missing component models. Review the complete result. Input hashes, fresh STEP files, export logs, FreeCAD log and per-board geometry results stay in the new output directory. The strict KiCad check runs after the installation checks succeed. It requires all 13 project ERC results and all 12 PCB DRC and schematic parity results.

1. Keep each board stem relative to `electronics/` in exactly one category. The installed tuple contains the FreeCAD feature name, XYZ translation in mm and yaw, pitch and roll in degrees. Transforms use the KiCad STEP export's original coordinates with model substitution and no user origin. Change the specified placement only after reviewing the mechanical datums.
2. Update the [review record](p4-review.json) after reviewing each modified layout. An old or absent PCB digest blocks acceptance, even for copper edits invisible in STEP. A matching digest binds the revision and does not establish release approval.
3. Import the populated geometry into `mechanical/domino-p4-electronics.FCStd`. Preserve the mounting orientation, wire entry directions and access clearances. Replace the feature in place. Remove superseded hardware through an explicit configuration change. Hiding a duplicate is insufficient.
4. Run the comparison again. It rejects missing projects or layouts, unclassified files, unresolved models, missing or hidden boards, the old USB hub installation and duplicate board features. It compares solids one to one using topology counts, vertex coordinates, face areas and centers, edge lengths, bounds, mass centers, volume and area. The absolute numerical tolerance is 0.00001 in the corresponding mm-based units. The two internal Motor51 diode marking unions use individually exported D702 and D703 references and their measured overlaps.
5. Recheck wiring, installation, static intersections, service access and all 61 poses against that exact saved revision. Geometry matching cannot prove electrical behavior, procurement, installed cable slack or physical fit.

The check recognizes named boards and duplicate populated compounds. It cannot identify every arbitrary solid renamed as unrelated hardware. Model substitution is limited to what KiCad resolves. Supplier accuracy and any drawing-only clearance reservations still require independent review.
