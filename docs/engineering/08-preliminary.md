# DMO-08 · Preliminary engineering study 01

**Historical study.** [Iteration 02](09-prototype.md) supersedes the board state and pending STM32 test below.

Working proposals alongside baseline 0.1. No shopping, PCB release or installed firmware implied.

## P0-Q · First reproducible behavior

From the project root, run the following independently of the arm.

```sh
cargo run --locked --bin domino-sim -- "Domino, look at me" --retry
cargo run --locked --bin domino-sim -- --no-axis
python3 -B -m unittest discover -s tests/reference
python3 -B mechanical/envelope.py
```

[Session](../../simulation/main.rs) accepts a quiet text command. It emits eye intent immediately, requests tilt at 150 ms, simulates arrival at 350 ms, requests home at 1050 ms and restores idle at 1250 ms. Times are animation hypotheses. Retry uses the same request ID within a session. A disabled axis emits unavailable and skips motion. This is a console trace with simulated feedback. There is no microphone, visual renderer, live motion, persistent deduplication or general language parser yet.

### Separate board experiment

The Mac found a UNO Q identifying as armothy. Read-only inspection showed Debian 13 aarch64, 3,755,704 kB MemTotal and running Arduino Router and App CLI services. The owner reassigned this board to Domino. A legacy armothy-recorder container remains active with the Arduino Router socket mounted. No dependency on the Mac arm session has been established. Leave the recorder intact during isolated Linux tests. Never select a board by enumeration order.

### Live Linux test

Run `python3 -B tools/uno_q_led.py "Domino, look at me"` from the project root. The [USB runner](../../tools/uno_q_led.py) selects the device specified by ANDROID_SERIAL and streams the session into Python over ADB. It uses the Linux user blue LED only, skips triggered or already lit configurations and leaves no installed app. Observed brightness 0 → 1 → 0, duplicate suppressed, unsupported command without a pulse, recorder still running. Optical output unobserved. No motion or MCU communication tested.

### Pending STM32 test

The installed arduino-flash script resets and halts the controller and erases flash sectors. Establish recovery for the existing image and check recorder dependencies before replacing it.

The [STM32 sketch](../../firmware/boards/uno-q/sketch/sketch.ino) compiled with arduino:zephyr:unoq core 1.0.0 and RouterBridge 0.4.3. The compiler reported 86,868 bytes program and 35,068 bytes globals. [App Lab Python](../../tools/app_lab_probe.py) is a paired source file for an isolated board. The two files are not a packaged App Lab project.

1. On a dedicated target record the installed application, known recovery image and board identity. Disconnect any arm hardware before changing firmware.
2. Use a fresh App Lab project with those two source files. Run once. Require an integer echo of 1 and separately observe one approximately 700 ms blue LED3 pulse. Stop the probe. Timeout means unknown delivery. Do not infer LED state from the echo.
3. Repeat with a known unloaded external pin only after pin assignment, voltage and reference ground are checked. No motor output in this experiment.

[UNO Q manual](https://docs.arduino.cc/tutorials/uno-q/user-manual) · [Bridge API](https://docs.arduino.cc/software/app-lab/bridge/bridge-api)

### Architecture after the probe

Keep one local session owner on the computer or Linux board. Text, voice and touch submit the same I01 request. Route I02 to independent desktop and removable screen renderers. For I03 use a separate motion endpoint with a negotiated boot token, increasing sequence, expiry in controller time and calibrated pose limits. Return I04 acceptance separately from position feedback. Invalidate queued poses on reset. Test expired, duplicate, out-of-range and reset cases with simulated time before introducing drives. The LED probe deliberately has no motion semantics.

## Component shortlist

| BOM | First candidate | What could change the choice |
|---|---|---|
| B01 | Owned [UNO Q](https://docs.arduino.cc/hardware/uno-q/) for integrated Linux and Zephyr | If shared, keep SIM on Mac and use independent Pi plus ESP32 for modular tests after inventory. |
| B05 | [Waveshare 5inch HDMI LCD (H) V4](https://www.waveshare.com/5inch-HDMI-LCD-H-V4.htm), 800 × 480 capacitive, HDMI video and USB touch | Check exact drawing including plugs. Test powered USB-C video hub, cold boot, 9-point touch and cable bend through tilt. Treat host display mode and direct Mac USB development as separate configurations until tested. |
| B07–08 | USB audio adapter with removable mic and torso speaker | Compare echo during speech and neck movement against a head mic. Keep speaker mass off tilt axis initially. |
| B09–10 | Feedback-capable geared tilt servo on a supported pivot | Weigh cartridge and measure balance first. Reject options without continuous torque data or thermal characterization, position reporting and a controllable stop. |
| B12–14 | P1S PLA+ unpowered fit sample, removable fascia and separate display tray | Measure panel, screw access, tray extraction and harness first. Reassess material after heat testing. |

## Control prototype · electrical allocation

First evaluate [ESP32-C6](https://docs.espressif.com/projects/esp-idf/en/latest/esp32c6/api-guides/coexist.html) for service and [RP2350B](https://www.raspberrypi.com/products/rp2350/) for motion. C6 shares RF time between Wi-Fi, Bluetooth LE and 802.15.4. Measure web latency, missed mesh messages and memory during simultaneous workloads. Compare a dedicated mesh coprocessor if contention is unacceptable. Validate Thread, Zigbee and Matter individually and document feasible combinations. RP2350B gives 48 GPIO and 12 PIO state machines. Compare against the UNO Q STM32 running the same multi-axis trajectory workload. Measure worst deadline miss and available memory. Preserve independent flashing and recovery on both processors.

| Logical group | Motion GPIO | Initial purpose |
|---|---:|---|
| Interprocessor | 4 | UART TX/RX and two flow control lines |
| Four axes | 12 | Step, direction and enable per axis |
| Feedback | 8 | Four quadrature pairs |
| Limits | 8 | Two inputs per axis |
| Carrier | 6 | Shared SPI with one select and I²C |
| Supervisor | 2 | Enable request and fault sense |
| Unallocated | 8 | Margin for mux conflicts and expansion |

This is a stress case for the required Robotics Carrier. Check alternate functions, boot states, debug, actual module breakouts and PIO instruction allocation before assigning pins. A 64-contact edge study reserves 10 grounds, 6 power, 4 recovery, 12 service GPIO and 32 motion GPIO. Route remaining motion signals underneath. Shared pads need one owner at a time. Verify the underside connector clears breadboard plastic with a physical coupon. Publish standalone pad access and permit direct wiring without cartridges.

For the first bench link use separate USB-powered development boards, verify both logic domains and cross TX/RX with a common reference. Leave power rails unbridged. On the carrier study cord input → protection → separate logic regulator and switchable actuator rail. Place fault inhibit outside user firmware. Budget logic from measured simultaneous display, host, radio and audio peaks. Size actuator path separately from measured peak current and stop behavior. Record startup sag, connector heating and reverse-feed tests before combining supplies.

## Mechanical study

![Four side elevations](../../mechanical/envelope.svg)

[Regenerate the drawing](../../mechanical/envelope.py). Dimensions in mm. Proposed head 148 wide × 86 deep × 94 tall, torso 154 × 126 × 96. The front face study allows roughly 20 mm each side and 14.6 mm above and below a 108 × 64.8 active area. PCB, glass, bezel, camera and cable margins remain unknown.

| Pose | Pivot forward / height | Pitch | Overall height | Lowest head point above deck |
|---|---|---|---|---|
| Sleep | 0 / 131 | 0° | 178 | −12 |
| Idle | 0 / 160 | 0° | 207 | 17 |
| Attend | 18 / 177 | +15° | 233.5 | 24.5 |
| Stretch | 0 / 190 | 0° | 237 | 47 |

Reserve a 92 deep × 14 deep vertically recessed opening across the top. A full 148 wide head leaves only 3 mm per side inside a 154 wide torso before walls. Try a narrower lower head skirt or widen the upper rim. Keep front controls below the recess and GPIO on the sides. Center and level the head before lowering. These four endpoint calculations leave the swept path, actual linkage, pinch clearance and tipping unverified.

Compare a folding two-link neck with independent pitch against a sliding lift with forward linkage. Both must supply 59 mm vertical travel and 18 mm reach. First print a side profile with movable pivot and dummy cartridge. At assumed 0.30 kg and 35 mm horizontal offset, static tilt torque is 0.30 × 9.81 × 0.035 = 0.103 N·m. At 0.45 kg and 55 mm it rises to 0.243 N·m. Measure both mass and offset before selecting a drive. Add acceleration, friction, harness drag and thermal margin separately.
