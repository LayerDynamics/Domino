# Domino Control

Control uses an ESP32-C6-DevKitC-1 for diagnostics and a Raspberry Pi Pico 2 for motion. The [MC01 module](Module/Module.kicad_pro) holds both development boards. The [SK01 socket](Socket/Socket.kicad_pro) adapts the module to a keyed IDC-20 breakout for independent development. The integrated P4 requires both [BP03 and RC03](../Backplane/README.md).

## MC01 and SK01 assembly

These are routed prototype designs for KiCad 10. Coordinates below use the component side with the Pico USB pointing north. The origin is the top left and Y increases southward.

| Board | Construction | Interfaces |
|---|---|---|
| MC01 | 26.67 × 138.43 mm, four copper layers, In1 ground and In2 VCTRL | J1/J2 Pico 2 (2 × 20 contacts), J3/J4 C6 (2 × 16 contacts), J5 underside header, J6/J7 edge contacts |
| SK01 | 50 × 44 mm, two copper layers, F.Cu VCTRL and B.Cu ground | J1 top socket, J2 keyed IDC-20 at (45.07, 22) mm. Four Ø2.7 mm holes at X 3.5 and 36.5, Y 3.5 and 40.5 mm |

1. Fit the Pico 2 to J1/J2 with USB north and the C6 to J3/J4 with USB south. Each row starts at its northern end. J1 follows Pico pins 1–20, J2 follows pins 40–21, and MC01 J3/J4 follow C6 J1/J3 respectively. The sockets accept 2.54 mm pitch headers. Use long-tail stacking sockets for the breadboard build and omit J5 in that build. Verify the pin reach and tail clearance on the actual parts.
2. For a removable socket build, use short tails at J1–J4. Fit the 2 × 10, 1.27 mm pitch male header J5 on MC01's underside and its female mate J1 on SK01's top. The connector centers are (13.335, 64.770) and (20, 22) mm respectively. Pin 1 is northeast on both in this view. This connector is unkeyed. Align with power off, check continuity, and support the overhanging ends before inserting USB cables.
3. SK01 J2 uses [idc20.csv](idc20.csv) directly. Use unloaded logic test equipment for independent tests. For the integrated build connect a straight ribbon to BP03 J1. The C6 and Pico use separate USB inputs with common logic ground. Only Pico pin 36 supplies VCTRL. Neither board accepts a 5 V feed from BP03 J7. Leave that output disconnected. Do not use VCTRL for motor power. Verify disabled-domain backfeed, logic loading, supply sequencing and bus ownership before connecting external hardware.
4. In the castellated variant omit J5. The [edge footprint](Module/Domino.pretty/Castellated_1x10_P2.54mm.kicad_mod) uses Ø1 mm finished holes on the board edge with Ø2 mm copper. J6 on the right maps to odd ribbon pins and J7 on the left maps to even pins, ordered north to south. The centers are X 26.67 and 0 mm respectively, Y 53.34 + 2.54 × row mm for rows 0 through 9. Keep any host laminate clear of projecting socket pins. Qualify half-hole fabrication, exposed copper, solder fillets, standoff and host clearances before release.

MC01 routes both UART data and the reserved flow-control pair. P_TX, P_RX, P_CTS and P_RTS are named from the Pico's perspective. A no-connect mark means that contact has no further MC01 copper connection. Some contacts are live supplies, USB, reset or boot pins on the installed development boards. Follow the vendor pinouts before using a stacking connector.

The [C6 layout drawing](https://docs.espressif.com/projects/esp-dev-kits/zh-cn/latest/_static/esp32-c6-devkitc-1/schematics/esp32-c6-devkitc-1-pcb-layout_v1.2.pdf) informs the nominal 22.86 mm row spacing. MC01 has a 19 × 9.15 mm routed opening at (3.835, 78.5) mm. The south edge at Y 87.65 mm clears the estimated antenna projection by 0.25 mm in plan. This geometric clearance gives no RF guarantee. Check the actual antenna, support fixture, socket below and assembled RF performance. The half-hole process, exact mating connector part numbers and insertion tolerances remain unqualified.

## Reopen and test the boards

Run `electronics/Control/check_boards.py` using KiCad Python and with `kicad-cli` on PATH. For a standard KiCad 10 macOS install use

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 -B electronics/Control/check_boards.py
```

The check reopens both PCBs, runs ERC and DRC with refill and schematic parity, verifies bus nets, coordinate alignment, pin spacing, castellated contacts and both controller maps, then rejects three in-memory faults. It does not test physical boards.

## Build and exercise on the host

From the repository root with a C++17 compiler, Arduino CLI (tested 1.6.0), Espressif core 3.3.10, Earle Philhower RP2040 core 5.5.1 and KiCad CLI installed, run

```sh
set -e
export CONTROL_OUT="$HOME/.domino/control"
mkdir -p "$CONTROL_OUT"
python3 -B electronics/Control/check_pins.py
bash simulation/verify-control.sh
bash firmware/boards/domino-control/build.sh
for b in Backplane RoboticsCarrier DominoP4/Torso; do
    kicad-cli sch export netlist --format kicadxml \
      -o "$CONTROL_OUT/${b##*/}.net.xml" "electronics/$b/${b##*/}.kicad_sch"
done
python3 electronics/Control/check_interface.py "$CONTROL_OUT"
```

These commands exercise the kinematic controller, the motion sketch against simulated serial servos, and the service sketch against host serial and HTTP substitutes. They build two images without flashing and check schematic nets. No physical tests run. Use the build script's `service` or `motion` argument to compile one independently.

## Connections and diagnostics

1. Use [idc20.csv](idc20.csv) to map Control to Backplane J1. J2 connects System and J3 connects RoboticsCarrier J1. The Pico alone supplies VCTRL. Use a shared logic ground. Keep unused System pins high impedance. The carrier host header shares the System UART, so avoid a second driver. I²C, SPI and PWM are assigned for expansion and unused in these sketches.
2. Use the ground and data rows in [bench_link.csv](../bench_link.csv) for the separate interprocessor connection. No flow control is used. The Pico reports a heartbeat every 250 ms. Loss of the C6 or System never grants motion authority.
3. At 115200 8N1, send `?` from System to IDC pin 4. Read one JSON line on pin 3. The same query works on C6 native USB. Example during a simulated peer outage

```json
{"boot":1,"count":15,"missed":0,"peer":false,"peer_boot":5,"peer_seq":10}
```

The counter increments on a nominal 100 ms schedule. Missed intervals are counted separately. Peer fields hold the last accepted heartbeat. On C6 native USB, `w` returns the local AP name, per-boot password and URL. The page polls read-only `/status`. Neither host transport commands motion.

## Motion boundaries

The Pico native USB parser accepts newline-terminated `status` and `stop`. Calibration, arm and timestamped pose commands are restricted to that parser. Calibration is volatile and requires three measured neutral encoder counts and installation signs. The controller expects XL330-M288-T units in position mode, IDs 1 front, 2 rear, 3 yaw at 57600 baud. It requires neutral feedback before enabling torque. It solves the five-bar in y and z with separate yaw. It has no independent pitch, roll or automatic homing. HOME_N is diagnostic only.

RC03 uses a normally closed healthy loop from J7.1 to J7.2. Opening it drops the relay request and the Pico latches a trip. Use an independent upstream latching power interlock. Keep motor power isolated pending physical verification. Use J10.1 to J101.1 as the full-current return and J10.2 to J101.2 for switched power. Route J8.2 to J105.2 adjacent to that return. Omit both pin 1 cable contacts on J8 and J105 to prevent a parallel motor return. The PCB pads remain grounded. An open power return can still stress data pins. No live disconnects. The previous direct motor feed and competing U2D2 driver must be absent. Verify polarity at J9, switched supply voltage, missing-supply backfeed, TTL levels and turn-around, relay release, external cutoff, loaded timing, mechanical stops and cable clearance before motion. The firmware has no independent measurement of relay contacts or motor rail voltage. RC03 U4 gates transmission with sensed motor power. Verify that the physical output stays inactive during rail transitions. Simulated poses and watchdog tests do not establish safe physical travel or reboot independence.

See the [C6 header map](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c6/esp32-c6-devkitc-1/user_guide.html), [XL330 control table](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/) and [DYNAMIXEL Protocol 2](https://emanual.robotis.com/docs/en/dxl/protocol2/).

## V15 wired variant

The allocation check covers header locations and pin conflicts. It reserves
both ends of RTS and CTS even when flow control is off. C6 J3.6 transmits
to System and J3.5 receives from System. Use the [Espressif v1.2 pinout](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c6/esp32-c6-devkitc-1/user_guide.html)
and [Pico 2 module drawing](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf)
to identify the end of each row before wiring.

On a breadboard with five holes per strip and three pitches across the
centre gap, outermost hole centres span 11 pitches. A centred 9-pitch
C6 footprint leaves one column on either side. A 7-pitch Pico 2 footprint
leaves two. Each pitch is 2.54 mm. These are nominal pin locations only.
Measure the actual jumper housing, module overhang and USB plug clearance.
MC01 is wider than either bare board. The centered outer jumper columns sit only 0.635 mm beyond the MC01 edges. Verify that the stacking sockets elevate the laminate enough to clear jumper housings on both sides.

For physical acceptance, record the module revision, row pitch, exposed
holes with both USB cables fitted, and continuity from both sides to the
socket and carrier. Repeat on the replacement module. Record scope traces
for GP6 and GP7 while capturing both UART heartbeats. A matching pin list
does not establish simultaneous timing or recovery.

### Alternate owner waveform image

Build separately with `bash firmware/boards/domino-control/build.sh waveform`
using CONTROL_OUT as above. This replaces the motion sketch when programmed.
It uses the same Pico 2 heartbeat UART and holds GP10 DIR and GP11 ENABLE
low. Disconnect actuator power and use unloaded logic probes for bench tests.

Send newline-terminated USB serial commands. `wave 1000 250 750 2000`
requests 1 kHz, 25% on GP6 and 75% on GP7 for 2000 ms. The channels share
one counter. Frequency accepts 50–20000 Hz, duty accepts 0–1000 per mille,
and duration accepts 1–5000 ms. Use `status` to query and `off` to stop.
The firmware requests low outputs on timeout, invalid commands or lost USB
serial connection. Verify actual levels and timing with a scope before use.
