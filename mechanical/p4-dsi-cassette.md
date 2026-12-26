# P4 removable DSI cassette

The current [assembly](domino-p4-electronics.FCStd) uses a drawing-based [Waveshare 5-DSI-TOUCH-A](https://www.waveshare.com/5-DSI-TOUCH-A.htm) in landscape. [Supplier drawing](https://files.waveshare.com/wiki/5-DSI-TOUCH-A/050-dsi-touch-a-PDF-20250422.pdf). Use the installed DSI configuration only.

## Mechanical interface

All dimensions in mm. The glass face stays at Y −54, centered on X 0 and Z 197. The frame retains the 132 × 94 × 20 envelope. The front pocket is 129.9 × 73.7 with R4.45 corners for a 129 × 72.8 panel. This gives 0.45 nominal clearance per side. Eight nominal panel bosses are modeled. Four outer screws secure the panel. Keep the rear-open left notch for the light sensor harness.

| Hardware | Quantity | Position and function |
|---|---:|---|
| M2.5 × 6 socket cap | 4 | X ±58.5, Z 166.5 and 227.5. Pass through 3 mm lugs for 3 mm nominal engagement. Confirm actual socket depth and pillar diameter before tightening. |
| M2 × 16 socket cap | 4 | X ±15, Z 157.75 and 236.25. Retain the cassette against the inner surround. Nominal 3.5 mm engagement. |
| Bonded M2 nut plates | 4 | 14 × 4 × 1 flange, Ø3.7 boss extending 6.3 from flange, nominal 0.2 bond layer. Locate with a jig on the inner face only. Custom provisional geometry. Qualify adhesive, creep and peel strength before relying on retention. |

[Printable frame STEP](p4-print-stages/Stage4_Cassette.step) and [STL](p4-print-stages/Stage4_Cassette.stl) use a front-down orientation. Inspect the thin side rails, bridging under the four seats and threaded pad reliefs in the slicer. Print fit and tolerances remain open.

## Service sequence to validate on hardware

1. Isolate all power. Support the front module. Check latch access and cable slack. Unplug the display supply at the panel by its housing, then release the DSI latch and withdraw the reinforced tip straight out. Move both leads clear of the cassette before withdrawal. Do not lift the module by either lead.
2. Release the camera cartridge plate, its retainers and the four light sensor fasteners using the existing front service procedure. They obstruct a straight pull of the surround if left in place. Protect both sensor connections.
3. Withdraw the surround, shadow lip and cassette as a supported unit where possible. Separate the cassette on the bench. For restricted access, back out the four M2 screws 5.5 mm and keep them in the frame. Full in-place removal of the upper right screw hits the board tray. A 60° short-key sector is checked, not hand access.
4. With the front trim off and the harness clear, the cassette can travel 40 mm toward −Y. Support the loosened screws. On the bench, remove the four outer M2.5 screws and lift the panel forward. Reverse these steps for assembly. Verify Qwiic clearance and full seating before closing.

The automated sweep covers the cassette after release and the panel on the bench. Full disassembly, simultaneous front removal, fastener access from outside and physical reinsertion remain unqualified. The original shadow lip masks the outer edge of the 110.32 × 62.28 viewing area. Keep essential content within the central 104 × 58 straight-on window until optical and touch tests. No exterior cut or software change was made.

## Wiring limits

Use the uncut [Waveshare 22-pin 200 mm opposite-contact FFC](https://www.waveshare.com/wiki/5-DSI-TOUCH-A). The rear view in the [installation photo](https://www.waveshare.com/w/upload/1/1f/5-DSI-TOUCH-A-details-3.jpg) faces toward −Y, so the socket opens toward +X. The revised drawing model reflects the previous rear component layout. The mounting axes, glass and frame are unchanged.

| Interface | Inserted end centre XYZ, mm | Contact face |
|---|---|---|
| [ASX00083 DISPLAY](https://docs.arduino.cc/resources/datasheets/ASX00083-datasheet.pdf#page=23) | 52.2845, 30.8437, 230.2155 | −Z, toward board |
| Panel | 29, −44.95, 190 | +Y, toward installer |

The installed strip includes both inserted tips. A cylindrical return above the carrier turns the strip toward the screen. A 24.8 mm quarter bend passes the microphone and camera wiring. A rounded lower loop stores slack. A final diagonal roll aligns the strip with the panel. Keep all four bends smooth and leave the loop free to move. Do not crease the ribbon, tape the loop flat or pull it taut.

| CAD measurement | Previous | Revised |
|---|---:|---:|
| Stock length including tips | 200 mm | 200 mm |
| Smallest inside radius | 1.121 mm | 2.342 mm |
| Shortest straight after carrier reinforcement | 0.706 mm | 8.656 mm |
| Shortest straight before panel reinforcement | 9.868 mm | 5.648 mm |
| Shortest straight between bends | 0.412 mm | 3.924 mm |

With both tips seated, shifting the rear return and the lower loop together by ±2 mm redistributes 4 mm of material between the loops. A separate 196 mm comparison reaches both seats, establishing at least 4 mm of geometric reserve in the 200 mm route. The comparison is virtual. Keep the supplied ribbon intact. For panel release the bottom loop moves 2 mm downward over a 4 mm tip stroke. This stroke and the reserve use the same material. Disconnect before moving the cassette 40 mm.

The model assumes 11.5 mm width, 0.20 mm thickness and two 5.5 mm long tips reinforced to 0.30 mm. Waveshare warns against folding or tightening the cable. The kit page, guide and mechanical drawing give no numerical bend limit or stiffener dimensions. Confirm the exact cable revision and supplier minimum inside radius. Measure the tips, seating depths and thickness. Check springback, latch loads and chafing with the cover closed. The tray has only 0.30 mm nominal clearance and a cassette screw comes within 0.27 mm during release. The route needs physical fit and tolerance checks. The CAD tests cannot establish stress or fatigue life.

## Display supply

Use the [Panel51 wiring schedule](../electronics/DominoP4/Power/Panel51/harness.csv) and supplied 110 mm lead. J52.1 carries protected 5 V and J52.3 is ground. The center contact is unused. The [guide and plug key](p4-panel-guide/) must be fitted before connection. Confirm polarity and continuity with power isolated. Verify slack at both housings, startup current and loaded voltage before use. Do not connect display power to JSPI1.

### Removing the panel plug with CT155 installed

1. Isolate power. Leave J52, the ADC leads and the CT155 harness seated. Support the display and identify the two wires passing together between the IOREF and +3V3 housings on the UNO Q.
2. Support the pair on the display side of the header. Pull only the panel plug housing straight toward +X through 4 mm. Let the first bend travel with the housing. Keep both wires in the gap between the housings and let the broad loop take up the movement. Keep the two wires in their original order. Stop if either wire catches a pin housing, pulls at J52 or pushes against the ribbon.
3. Move the released housing clear before opening the ribbon latch. Reverse the sequence to install. Check that the leads remain slack, with no kinks or load on either latch.

The [service path](../tools/p4-dsi-power.py) preserves 96.5 mm of free length per conductor and a 6 mm minimum modeled bend radius. The previous lateral pull crossed the +3V3 housing after 0.75 mm of plug travel. The [cassette check](../tools/p4-dsi-check.FCMacro) replays that failure, then measures both wires against both housings at 0.25 mm increments. Minimum modeled gap is 0.221 mm. A combined 0.20 mm approach from dimensional variation and lead displacement would leave only 0.021 mm. This is a nominal path with limited tolerance. Validate wire stiffness, housing size, actual access and strain-free release on a sample before accepting the procedure. No clamp or disconnection of unrelated leads is assumed.

## Rebuild and check

Run `bash tools/build-p4-chassis.sh` for a staged rebuild. Run `python3 -B tools/p4.py run integrated` on the saved assembly. Reject any intersection or missing pose. Confirm actual cable bend limits, latch preload and stiffener length on hardware.
