# P4 side-service electronics and frame

**Revision boundary.** The print and fastener instructions below apply to
domino-p4-carrier.FCStd only. In domino-p4-inlet.FCStd the Media Carrier
installation raised the UNO Q 9 mm and removed the BoardM2 fasteners and
original tray bosses. The nearest tray surfaces are 2.023 mm from the UNO Q
and 2.025 mm from ASX00083. These minimum distances are not standoff heights.
The disconnected stack clears an 84 mm leftward withdrawal in nominal CAD,
but the boards have no modeled retention to the tray. Do not print this
earlier tray for the stacked configuration. Check mounting, connector access
and withdrawal together after fitting the new supports.

Open the complete carrier revision (archived domino-p4-carrier.FCStd). Hide Wrap, ServiceLid and the head groups to inspect Electronics → BoardTray and Ground → LeftFrame / RightFrame. The view below isolates the assembly with the tray drawn out 31 mm. The two retaining screws have been removed.

![Service view](domino-p4-carrier.png)

## Print and assemble

Use Pan and Wrap from this package together. The earlier reinforced pan lacks six mounting holes. The older shell opening traps the populated board. The 18 drive parts are unchanged.

1. Slice the tray upright as supplied, both side trusses flat and Pan rib side up. Start at 0.20 mm with a 0.4 mm nozzle, five walls and 40% gyroid. These four files sliced without supports. Use normal automatic supports at 35° for Wrap and check the long span above the tray. Use the actual P1S filament profile. Clear horizontal pilot holes of sag before tapping.
2. Hand tap four 1.7 mm tray boss pilots M2 × 0.4 and the two 2.6 mm underside tray pilots M3 × 0.5. Tap the frame top and bottom pilots M3 × 0.5. Check screw engagement and avoid bottoming in the blind holes. Printed threads need bench testing for repeated service.
3. Fasten each frame to the pan with two M3 × 12 button heads from below. Place the longer overhang toward the front controls. The upper holes align with the existing service lid at Y −62 and +65. Use four more M3 × 12 screws through the lid. The trusses are independently replaceable.
4. Seat the UNO Q on the four bosses with its USB-C port facing the open notch. Use four M2 × 10 low-profile screws with heads no wider than 3.8 mm and no taller than 1.6 mm. Check local PCB contact and add insulation if required before powering. The two underside slots expose the board connectors when the carrier is removed.
5. Slide the tray in from the left along the pan. Align the two clearance holes and install two M3 × 8 button heads from below. M3 head envelopes are 5.7 mm diameter by 2 mm. Threads are represented by core geometry. Use a driver shaft up to 6 mm diameter.

## Service and customization

Disconnect power, support the robot and unplug USB and internal harnesses before withdrawal. Release the two M3 × 8 screws. Pull straight left by the raised edge with at least 85 mm of free desk space. The tray rests on the pan and must be supported as it exits. A wired or shield-equipped assembly needs its own clearance check.

For another board, retain the 78.5 × 56.5 mm footprint and fastener centers 26 and 61 mm from the leftmost end, both 24.5 mm from the front edge. The installed tray base is at Z 10. Keep the disconnected populated stack within the verified 25.1 mm height or recheck the exit. The 16 × 10 mm USB plug clearance is an assumed envelope. Check the chosen cable overmold.

## Provenance and checks

The [Arduino ABX00162 simplified STEP](https://docs.arduino.cc/resources/models/ABX00162-step.zip) in the previous assembly has 128 solids. The archive member hash is in mechanical/p4-parts.csv. The generator uses the true minimum X and PCB top face inner wires. It retains the existing board elevation. The checked assembly includes the installed drives, fascia, switches and power jack. No new harness, add-on shield or material strength rating is implied.

Run FreeCADCmd tools/p4-carrier-check.FCMacro from the repository root. Require the PASS UNO frame clear line. To regenerate, set P4_OUT to an empty export directory and run FreeCADCmd tools/p4-carrier.FCMacro against the preserved domino-p4-chassis.FCStd input. Validate any new exports before replacing this revision.
