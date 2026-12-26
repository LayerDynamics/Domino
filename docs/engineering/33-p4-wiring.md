# P4 wiring • upright engineering revision

**Unpowered fit review only.** Open [DominoP4](../../electronics/DominoP4/DominoP4.kicad_pro) and populated assembly (archived domino-p4-boards.FCStd). The system project has a root sheet and five child sheets. Its empty parent layout is unused. Open [Power](../../electronics/DominoP4/Power/Power.kicad_pro), [Torso](../../electronics/DominoP4/Torso/Torso.kicad_pro) and [HeadAKeyed](../../electronics/DominoP4/Head/OptionA/HeadAKeyed.kicad_pro) for PCB edits. See the [distribution guide](../../electronics/DominoP4/README.md) for physical wiring and limitations. The earlier [removable harness](32-p4-harness.md) remains the reference for dock termination.

## Open chassis with head-mounted System

Use [the combined FreeCAD assembly](../../mechanical/domino-p4-electronics.FCStd) for installed geometry. The [service sequence](../../mechanical/p4-electronics/README.md) assumes all power removed. The following changes supersede the Vision J1 installation procedure.

| Connection | Installed geometry | Outstanding work |
|---|---|---|
| UNO Q to ASX00083 | Both boards move together under the head roof. Widened right Bonnet USB-C cutout (`22 × 14 mm`, `R2`) clears both the `13 × 7 mm` plug approach and `16 × 10 mm` overmold/finger-grip gauges (`0.0000 mm³` overlap). | Bench-verify PD 5 V / 3 A negotiation, cooling, and moving load. |
| Qwiic 1 to LightIn | Four local wires with both terminal sets. | Verify purchased cable, latch operation and pin order. |
| B3 to camera J1 | Local tapered flex envelope (`CSIFlexLoop`, all 24 solids BOP-clean), both ends in the head. | Specify a manufacturable flex, contact faces and bend radii. The old 500 mm length no longer applies. |
| BP03 J1 to SK01 J2 and BP03 J3 to RC03 J1 | Two IDC20 paths with four five-way strips each (`ControlStrip3` lowered to `z3=83.25`, `8.250 mm` sleep clearance; tightest strip `ControlStrip2` at `2.350 mm`; all 7 GPIO/debug corridors clear). | Validate keyed engagement and straight-through continuity against [the pin map](../../electronics/Control/idc20.csv). |
| System UART (`BP03 J2`) | **Resolved 3.3 V CMOS endpoint (do not wire to 1.8 V UNO Q `JCTL`/`JMISC` MPU pins).** Wire `BP03 J2` pins `1 (GND)`, `3 (CTRL_TX -> D0 RX)`, `4 (CTRL_RX <- D1 TX)` to UNO Q STM32U585 `JDIGITAL` `Serial1` (native 3.3 V CMOS). Leave `BP03 J2.2 (VCTRL)` unconnected so regulators never fight. | Bench-verify 115200 8N1 framing and zero backfeed before closing the harness. |
| Head audio and display | HeadAKeyed uses separate microphone and amplifier connectors. Panel51 J52 powers the DSI display. | Keep J201 and J207 disconnected pending verified 1.8 V audio and VIN harnesses. Verify kit lead polarity with power isolated. |
| Front controls (`Fascia`) | `tools/p4-controls.FCMacro` verifies two independent tactile buttons (`PianoKey` = Back, `PianoKey001` = Select, `0.35 mm` axial travel) and clickable rotary push encoder (`Dial`/`Rotary` Adafruit 5880, keyed D-flat bore `0.10 mm` fit, `0.80 mm` push travel, `r=12.01 mm` rotation sweep, `0` collisions). | Confirm physical click feel, debounce, and quadrature direction on bench. |

**`BP03 J6/J7/J8` Isolation & Power Lock:** Keep `BP03 J6`, `J7 (CTRL5)`, and `J8 (SYS5)` isolated and unpopulated in the head-compute P4 build. UNO Q + `HeadHubEnvelope` draw 5 V / 3 A via USB-C PD (never parallel `BP03 J8` with USB-C VBUS without an ideal-diode ORing controller), while actuators (`RC03 J9/J10`) and audio (`PowerBoard F503`) remain on the separate D24V90F5 buck rail. If `J6/J7/J8` are enabled later, feed `J6` from a dedicated externally regulated 5 V source with upstream backfeed blocking, measure inrush into `C1–C3` (`10 µF` each), and size Littelfuse 157 branch fuses (`F1` baseline 1 A, `F2` baseline 3 A) at 1.5× measured steady-state current. See [backplane power constraints](../../electronics/Backplane/README.md).

## Historical Vision J1 cable installation

The [P4 vision J1](../../mechanical/inputs/domino-p4-vision-j1.FCStd) donor predates the head-mounted computer. The older wired file retains the partial CSI loop for comparison.

| Run | Geometry in vision J1 | Remaining fit check |
|---|---|---|
| J501–J505 power pairs | Ten routed leads including J505 through J13 to J205 | Physical termination, service slack and motion |
| J303–J304 CSI | Formed 500 mm strip, estimated J1 slot | Contact face, stiffeners, bend limits and retention |
| J17–J18 sensor dock | Five dock wires and all three tails in vision J1 | Verify keying, continuity and restraint on hardware |
| J301–J302 video | USBFireWire up-angle HDMI at J302, straight J301 STEP in stock | Verify insertion depth, exit side and backshell against samples |
| J305–J306 touch | USBFireWire up-angle Micro-B at J306, straight USB-A J305 STEP in stock | Confirm up-angle plug and hub end |
| J307–J308 audio | USB route to interface envelope | Mate USB ends and add digital audio, microphone and speaker leads |
| J309–J310 PD and J311–J312 host | Cable-level schematic, UNO receptacle access | Actual external cable and hub geometry |

The media channel shapes do not establish a complete run to the external hub. Do not use their lengths as cut lengths.

## Host and purchased cables

### UNO Q service access

J311.1 to J312.1 on HOST_LINK represents the complete captive USB-C
cable. These numbers identify the cable endpoints, not USB-C contact
numbers. Keep the purchased cable intact. The schematic does not validate
the hub's power negotiation or video support.

Both underside sockets are occupied by ASX00083 in the wired and inlet
assemblies. The 6.5 × 39.5 mm access prisms clear the tray and pan by
0.35 mm. This does not provide a second set of free sockets. The nominal
16 × 10 mm host plug envelope clears the wrap by 6.5 mm after the board
stack was raised 9 mm. Check the actual hub overmold and cable bend before
freezing the tray opening. The earlier wired and inlet assemblies lack
retention. The amplifier and vision J1 revisions include stack keepers.
Unplug B3 and move the loose tail clear before withdrawing that tray.

| Path | End A | End B | Selection and limits |
|---|---|---|---|
| Host | [A8355](https://www.anker.com/products/a8355) captive C | UNO Q USB-C | External hub. [Arduino desktop configuration](https://docs.arduino.cc/tutorials/uno-q/single-board-computer/) requires sufficient PD through the hub. Verify 5 V, 3 A at the board and the combined USB load before using this hub. |
| Video | Hub HDMI A | Waveshare LCD H V4 HDMI A | [USBFireWire RR-3U-3S-24G](https://www.usbfirewire.com/parts/rr-3u-3s-xxg.html) fit study. Check pin 14 before assuming HEAC. |
| Touch | Hub USB-A 1 | LCD touch Micro-B | [USBFireWire RR-AUMCB-24G](https://www.usbfirewire.com/parts/rr-aumcb-xxg.html) fit study. |
| Camera | [Media Carrier](https://docs.arduino.cc/tutorials/uno-media-carrier/user-manual/) B3 CSI0, 22 contacts | Camera Module 2 IMX219, 15 contacts | [500 mm Mini–Standard Camera Cable](https://www.raspberrypi.com/products/camera-cable/?variant=camera-cable-std-mini-500). Keep intact. Confirm contact faces, folds, travel and reach before locking. The prototype camera supersedes the autofocus choice here. Autofocus remains a separate product requirement. |
| Audio | Hub USB-A 2 | MCHStreamer Lite USB-B | [USBAB1ML](https://www.startech.com/en-us/products/usbab1ml) candidate. Verify lateral exit and USB current. |

## Discrete wiring

Read contact numbers at the module or keyed plug. Check continuity before mating. [Arduino QWIIC1](https://docs.arduino.cc/resources/datasheets/ABX00162-datasheet.pdf) carries ground, 3V3, SDA, SCL on 1 through 4 respectively.

1. Make three custom cable assemblies for the SensorHarness group in mechanical/inputs/domino-p4-vision-j1.FCStd. Use four [JST SHR-04V-S-B housings and sixteen SSH-003T-P0.2 contacts](https://www.jst-mfg.com/product/pdf/eng/eSH.pdf). The plug and crimp shapes are drawing-based approximations. QWIIC1 uses a copy of the light board socket at the UNO envelope. Confirm the key and contact order against actual boards. Use flexible stranded 30 AWG with assumed 0.70 mm insulation OD. Start with four 240 mm blanks for J1–J17, four 210 mm for J18–J2 and four 65 mm for J2–J3. Crimp one end, dress through the guides, then mark the second end on the fixture before trimming for the actual crimp or solder process. Do not leave surplus in the mechanism.

   | Centerline in mm excluding stripped ends | GND | 3V3 | SDA | SCL |
   |---|---:|---:|---:|---:|
   | UNO Q to J17 |209.29|212.42|209.84|213.93|
   | J18 to VEML7700 |175.84|179.97|176.59|180.96|
   | VEML7700 to VL53L4CD |40.59|37.78|35.02|32.29|

   Number each dock by increasing assembly X. Connect 1 to 1 and bridge to 5 with a separate formed ground link (12.43 mm centerline per dock), 2 to 3, 3 to 2, 4 to 4. Wire moving halves straight across. Mark orientation because reversing swaps SDA and SCL. Connect the sensor jumper pin for pin. Keep motor power off this dock. Check continuity and isolation unpowered.

   Bond the two slotted TPU combs to the dock lands and the jumper comb to the bonnet notch. Release wires from the slots before separating the bonnet. Verify adhesion, pull retention, service access and flex on hardware. Run tools/check-qt-fit.FCMacro from the project root in FreeCADCmd to check the saved pose. Require the final cables_checked=3 line.
2. Use the two [miniDSP](https://www.minidsp.com/images/documents/MCHStreamer%20User%20Manual.pdf) 2×6 2 mm leads. Confirm I²S master pin assignment first. J4 is J1 on the interface and J5 is J3. J4.10 clocks J6/J7/J8 pin 3. J4.12 feeds J6/J7 pin 5 and J8.4. Both [6049](https://github.com/adafruit/Adafruit-I2S-MEMS-Microphone-Breakout-PCB) outputs on pin 4 share J4.2. J5.2 feeds both mic pin 1 and right mic pin 6. Left mic pin 6 goes to ground. J4.11 and J5.1 return to the common ground and all three JP2 pin 2 contacts.
3. Connect J4.1 to [stereo 6513](https://github.com/adafruit/Adafruit-MAX98357-I2S-Amp-Breakout) J8.5. Leave gain open. J9/J10 terminal 1 goes to the corresponding speaker negative and 2 to positive. Keep all four speaker wires separate. Limit output for the speaker rating before playback.
4. Use the [power deck wiring](../../electronics/DominoP4/Power/harness.csv) and [assembly notes](../../electronics/DominoP4/README.md). F501/F502/F503 replace all three inline references. Keep power disconnected.

## Geometry and checks

The [stock manifest](../../mechanical/stock/P4-harness/sources.csv) identifies vendor STEP files. The [camera drawing](https://pip.raspberrypi.com/categories/1205-design-files) informed a reduced model with estimated depth. The audio interface and display elbows are space reservations. The external hub, cable ends and strain reliefs lack verified installed models. The Media Carrier occupies both underside connectors. Remove it to restore direct access. The raised stack still needs positive retention. Check removal with cables disconnected.

Run FreeCADCmd with tools/p4-wired.FCMacro from the repository root and P4_OUT set to a separate output directory. Check READBACK and every HIT. The 58.0957 mm³ intersection at the two pin strips is present in the simplified Arduino models. Verify installed stack height physically. The flat loop uses an assumed 16 × 0.30 mm section and 15 mm return radius. Both tails to the camera sockets remain open. The other three sweeps end at the torso comb. Actual pigtails, amp power routing, display plug fits, closed shell movement and other poses remain unverified. Recalculate moving mass before relying on the previous balance.

Export KiCad XML with kicad-cli sch export netlist --format kicadxml and run electronics/DominoP4/verify.py against that file. The test compares 86 nets and 24 reserved contacts. It removes each contact in turn, merges every pair of active nets and exchanges SDA and SCL in memory before restoring and checking the original connectivity. For the original root harness only, use the [probe schedule](../../electronics/DominoP4/continuity.csv) only on an isolated, unpowered passive harness with all electronics unplugged and F1 and F2 removed to isolate the three positive nets. Check isolation between different nets separately. The schedule gives expected results only. qt.circuit.tsx is a separate passive breakout for unpowered continuity checks. Its headers use 2.54 mm pitch and require adapter leads.

## Vision revision of the amplifier assembly

The [installed vision geometry and service sequence](../../mechanical/stock/P4-vision/README.md) supersede the partial CSI loop for domino-p4-amplifier.FCStd only.

### Camera connector trace

J303 denotes ASX00083 B3, J304 denotes Camera Module 2 J1. Pin numbers below are connector numbers, independent of drawing orientation.

| J303 | J304 | Intended cable function |
|---|---|---|
| 2, 3 | 2, 3 | D0 negative, positive |
| 5, 6 | 5, 6 | D1 negative, positive |
| 8, 9 | 8, 9 | Clock negative, positive |
| 17 | 11 | IO0 to ENABLE |
| 18 | 12 | IO1 cable position, camera PCB leaves pin 12 open |
| 20, 21 | 13, 14 | SCL, SDA |
| 22 | 15 | 3.3 V |
| 1, 4, 7, 10, 13, 16, 19 | 1, 4, 7, 10 | Ground group, individual cable bonds unverified |
| 11, 12, 14, 15 | — | Unused extra data lanes |

[Camera board schematic](https://pip-assets.raspberrypi.com/categories/1205-design-files/documents/RP-008150-DS-1-camera-module-2-schematics.pdf). IO1 continuity to the flex contact does not establish a second camera control input. Check the detached cable end numbering, continuity, ground bonds and isolation before installation. The KiCad export describes intended connectivity. The mechanical check compares the historical wired and inlet loops with the amplifier and J1 revisions. Only the latter two model both cable ends in the sockets.

### Touch USB connection, J305 to J306

| Hub USB-A J305 | Display Micro-B J306 | Signal |
|---|---|---|
| 1 | 1 | VBUS |
| 2 | 2 | D− |
| 3 | 3 | D+ |
| — | 4 | ID, leave open |
| 4 | 5 | GND |

In the upright vision-j1 assembly the straight Adafruit 592 plug placement intersects the bonnet by 35.9899 mm³. Reject that placement.

### Vision J1 display cartridge fit study

The saved mechanical/inputs/domino-p4-vision-j1.FCStd uses the two USBFireWire up-angle display ends. The original HDMIElbowAllowance and USBElbowAllowance object IDs are retained. Each has SourceURL, SourceSHA256 and ImportScale. Original STEP files live under mechanical/stock/P4-elbows. The HDMI file declares inches for millimetre-scale coordinates. Divide imported lengths by 25.4. This gives a 4.401 mm mating blade thickness consistent with the [4.4 mm drawing](https://www.usbfirewire.com/wp-content/uploads/pdfs/RR-3U-3S-XXG_TechnicalDrawing.pdf). Outer dimensions vary between drawing and STEP. Verify production revision. Micro-B uses native millimetres.

The initial USBFireWire integration changed only the head segments. HDMI uses 7.3 mm OD, touch assumes 3.2 mm OD and extends into the hollow boot. The following Vision J1 update supersedes that narrow neck path. The 24 inch SKU choices are provisional pending service loop and hub routing. The camera ribbon has a shallow relief bow adding 0.023 mm of path over its original volume-based estimate. Minimum static HDMI gap to the ribbon is 0.286 mm.

Strict cartridge fit remains open. The uncut HDMI plug fills the receptacle tongue region (38.639 mm³ common volume). Micro-B has 1.398 mm³ common volume. Check physical mating, key orientation and insertion depth before printing or ordering. Do not trim vendor geometry to clear the tests.

Cassette has a rear-open 39.4 mm high bay with R2.5 roots. PortBridge uses two nominal M2 × 16 screws in 1.7 mm pilot holes. Confirm pilot sizes and pullout on printed stock. PortBridge reinforces the opening and does not clamp the cables. For service with power removed, open the rear shell, support both leads, remove PortScrew1 and PortScrew2, lift the bridge rearward and withdraw both plugs along +X before removing the display. Check actual withdrawal space with cable slack before fabrication.

The HDMI cartridge tools were retired with the switch to DSI.


### Vision J1 rolling loop and connector study

In [Vision J1](../../mechanical/inputs/domino-p4-vision-j1.FCStd), orange identifies HDMI, blue touch and violet audio. The three hidden reference objects Waveshare, HDMIElbowAllowance and USBElbowAllowance retain the original models for strict comparison. Exclude these duplicates from mass and interference totals. The visible DisplaySeated, HDMISeated and TouchSeated are engineering assumptions. Never machine a connector to match them.

The HDMI plug assumes an open 1 × 11 mm slot extending 4.7 mm into the blade. The display model uses a 6.94 × 1.91 mm Micro-B inner envelope and latch reliefs based on [USB-IF Group 7, pp. 33–34](https://usb.org/sites/default/files/CabConn20.pdf). TouchSeated assumes flat spring contacts. Withdrawal assumes depressed latches. Zero overlap here does not establish real engagement, retention, tolerance or contact force. Check both ends on an unpowered display.

1. Before dressing the head, pass the straight hub end through the enlarged 22.4 × 12.8 mm bonnet opening. The 20.8 × 11 mm gauge checks the local opening. Install the loose lead before closing the torso. The hub end remains unplaced.
2. Seat the HDMI jacket in the 8 mm split comb bore and form a U with 21 mm centerline radius. Allow 179.97 mm from comb to head reference. Preserve the last 25 mm straight on all three leads. Audio exits at Y 46 mm, touch and video at Y 41 mm. Keep the free touch span at 124 mm plus 10 mm in the boot.
3. Support the neck end during service. Allow the touch arch to flatten during the 7 mm pull. The loose comb needs physical retention testing. Confirm permissible static and repeated-flex radii with the supplier, including the 18 mm head bend. Test strain relief, twist and pinch clearance before powering motion.
