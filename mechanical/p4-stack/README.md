# P4 removable stack

Open ../domino-p4-amplifier.FCStd. BoardTray is in Electronics. StackHardware contains the four shelves, four keepers and eight fastener solids. The left end is the USB-C end. A is the side nearest Y=0. RA sits at Y=-30.5 mm beside the angled board edge. Keep each matched part in its named position.

1. Print one of each STL in mm, flat as supplied. Keep supports out of the nut pockets and bores. Use solid perimeter material around the pockets. Clear the four 2.32 mm passages by hand if needed.
2. Seat four M2 hex nuts (4 mm across flats, 1.6 mm thick) from underneath. Temporarily retain with tape while assembling off the pan. Place ASX00083 on the four pads. Set each shelf on the board edge with its raised lip facing out.
3. Align both headers before lowering the UNO Q parallel onto the shelves. Confirm full mating without screw force. Verify all pads bear on bare laminate. If either board rocks or bows, stop and fit the shelf heights to the measured stack.
4. Align each keeper above its shelf. Start four fully threaded M2 × 25 socket screws. Snug diagonally by hand only until movement stops. The 0.12 mm shoulder gaps are intentional. Remove tape and check every tip stays recessed (1 mm nominal). Threads are modeled as smooth envelopes.
5. Slide in from the USB end and reinstall both original M3 pan screws. Disconnect power, cables and underside accessories and remove those two screws before sliding the intact tray out again. The Media Carrier occupies the UNO connectors. The two slots expose the carrier underside.

From repository root, use FreeCADCmd on tools/p4-amplifier.FCMacro then tools/p4-stack.FCMacro with the same fresh absolute P4_OUT directory. The second macro updates the staged assembly. Run tools/check-stack.FCMacro with P4_OUT set for staging or unset for the installed file. Require the PASS UNO line. Nominal CAD checks exclude plug-specific fit, print tolerances, vibration and clamp force.
