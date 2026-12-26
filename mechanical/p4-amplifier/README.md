# P4 amplifier harness • upright fit revision

Open the full assembly (archived domino-p4-amplifier.FCStd) and expand AmplifierHarness. The separate STEP (archived J505-J13-J205.step) isolates the harness hardware and both PCBs. The clamp bases are integral to Wrap and Bonnet in the full assembly. Use the matching Wrap, Bonnet and both shortened media comb halves together. The two cap files each represent one part.

## Wiring

| J505 Phoenix 1715022 | J13 JST PHR-2 | J205 B2B-PH-K-S | Jacket centerline | Smallest sampled radius |
|---|---|---|---:|---:|
| 1 fused amplifier 5 V | 1 | 1 | 341.73 mm | 5.38 mm |
| 2 output return | 2 | 2 | 342.76 mm | 6.87 mm |

The drawing assumes two flexible 24 AWG conductors with 1.32 mm jacket OD. Do not cut from these jacket lengths. Allow for the crimp, terminal insertion, motion and dressing after a trial fit. The [Phoenix drawing](https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-mkds-15-2-1715022?type=pdf) specifies 7 mm stripping. The library terminal cavity is 6.6 mm deep. The modeled remaining 0.4 mm lies outside the opening. Confirm actual insertion, insulation setback and clamp engagement on hardware. This design uses bare stranded ends at J505. Check both jacket and crimp against the [JST PH drawing](https://www.jst.com/wp-content/uploads/2025/06/ePH.pdf). Each J13 cavity receives one SPH-002T-P0.5S contact.

J13 is the harness end at the head. Disconnect there to separate the head circuitry. No extra inline connector or permanent splice is required. J505 and J205 retain the KiCad library geometry. J13 uses a reconstructed housing, retention stop and simplified formed metal barrels and sockets. The drawing does not fully specify the contact springs or latch tolerances. Buy the housing and contacts. Do not print them.

## Installation and removal

1. Disconnect all power and USB. With the covers accessible, feed the two unterminated J505 ends from the head toward the torso. The assembled J13 housing cannot pass through the bonnet wire opening.
2. Dress the U loop beside the media cables and seat the jackets in the two saddles. Fit the cap marked by its file location at each end with two M2 × 8 thread-forming screws per cap. The screw solids represent nominal roots, without threads. The model shows the first contact position with 0.12 mm closing travel. Verify grip, jacket integrity, pilot sizing and pullout on test prints before setting final compression.
3. Connect J13 to J205 and terminate J505 by pin number. For full removal, release J505 first, free both clamps, unplug J13 by its housing and withdraw the free J505 ends toward the head. Keep loose strands away from the mechanism.
4. Check each path with power disconnected and modules isolated. Verify no cross-short, correct polarity and no pull on either termination over full travel. The upright check alone does not qualify live operation. Confirm the wire flex rating, amplifier load, connector and fuse coordination and inlet polarity before power.

## Regeneration

From the project root run FreeCADCmd with tools/p4-amplifier.FCMacro, then tools/export-amplifier.FCMacro. P4_OUT can select a separate existing output directory. The exporter reads the saved project assembly. Run P4_REQUIRE_COMPLETE=1 bash tools/check-regulator-loom.sh with DOMINO_CHECK_DIR set to a private report directory and FREECAD_CMD set to FreeCADCmd. The plug check samples the rigid assembly every 0.5 mm through 6 mm of extraction with the flexible tails released. It excludes wire flex, grip and hand access.
