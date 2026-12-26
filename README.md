# Domino

**P4 engineering model** · [FreeCAD](mechanical/domino-p4-electronics.FCStd) · [Installed PCBs](docs/engineering/p4-board-inventory.md) · [J52 guide and plug key](mechanical/p4-panel-guide/) · [Part exports](mechanical/p4-print-stages/) · [Scope and limitations](mechanical/README.md)

This is a development snapshot. Electrical protection, harness retention and thermal qualification remain open. Keep the hardware unpowered. The seven-board consolidation is a design target. Earlier milestone notes describe historical configurations.

[P4 hardware workflow and verification](docs/engineering/p4-workflow.md) · `python3 -B tools/p4.py status`

[Populated head P1 and through-neck wiring](docs/engineering/23-head.md)

[Display connector clearances and unpowered bench head](docs/engineering/22-display.md)

[Native sensor decoders and UNO Q installation](docs/engineering/21-decoders.md)

[Guided lift R5, independent head rotation and sizing](docs/engineering/20-articulation.md)

[Reference body R4, display, drawer and live board interfaces](docs/engineering/19-body.md)

[Source map, eight operator sections and dual-MCU requirements](docs/engineering/16-layout.md)

[Functional requirements](docs/engineering/17-acceptance.md) · [Observed behavior and remaining work](docs/engineering/18-results.md)

Run from this directory with Cargo and ADB installed. Set CARGO_TARGET_DIR to an external build directory.

```sh
# For hardware access, choose the UNO Q serial shown by adb devices.
# export ANDROID_SERIAL=your-board-serial
export CARGO_TARGET_DIR="$HOME/.domino/native-target"
cargo build --locked --bins
./verify.sh
./tools/desktop.sh
```

The launcher targets the installed UNO Q services. Open System → Power for virtual current and voltage. These controls affect simulated loads only. Board applications under Studio are real processes. For speech and language features install llama-completion, whisper-cli and espeak on PATH. DOMINO_MODELS defaults to ~/.domino/models and expects SmolLM2-135M-Instruct Q4_K_M as smol.gguf and Whisper ggml-tiny.en.bin as tiny.en.bin. Inference runs on the desktop. Onboard idle behavior and the automation service continue independently.

Open http://127.0.0.1:63064/ after startup. The bench targets UNO Q. For a hardware-free check use `cargo run --locked --bin domino-sim -- --no-axis --retry`. Verification additionally uses a C11 compiler, a C++14 compiler and Python 3 for reference comparisons.

[UNO Q cold boot and ambient input bench protocol](docs/engineering/15-ambient.md)

[Current native core, build and verification](docs/engineering/14-native.md) · Rust Linux services and app manager, C++ firmware, Rust desktop and simulator, optional Python scripting.

[Engineering baseline 0.2](docs/engineering/README.md) / [Formal specification](docs/engineering/01-product.md)

Domino is a general-purpose robotics and automation computer that ships as a local-first desk companion. Owners can modify, replace, remove or repurpose the supplied body, controls, display, AI compute and companion software.

## Owner control

**Make common modifications easy without making unconventional ones difficult.** Every proposed convenience must leave a practical way to build without it.

- Document direct GPIO access, pin assignments, electrical limits, programming and firmware recovery. Owners must be able to run their own firmware and connect ordinary electronics without a Domino SDK, accessory registration, companion runtime or online service.
- Offer interchangeable cartridges as an optional shortcut. The reference design supports variable widths, shared mounting positions across compatible bays and a removable carrier. Owners can replace the whole carrier with a custom panel or connect directly to the core.
- Keep AI integration optional. A maker can run a standalone automation and later expose selected controls or readings to the companion.

![P4 drive layout from the five-bar design study](docs/engineering/domino-p4-drives.png)

## Open development and official hardware

Domino will be fully open source. Anyone should be able to build, modify and contribute to the same design offered for purchase as the official Domino. Buying the assembled device pays for parts, assembly and testing. Every core capability must also work on a self-built unit.

1. **Private prototype.** Keep editable sources, component choices, build instructions and test results together from the first bench build.
2. **Public development.** Publish versioned sources with licenses, contribution instructions and a way to report build issues. Include editable mechanical CAD, print files, native schematics and PCB layouts, fabrication files, parts lists, firmware, OS and kernel sources, companion software, applications, tools and assets. Document third-party dependencies, including how to obtain and run compatible local models.
3. **Independent build.** Have a maker outside the design team source parts, assemble, flash and calibrate a unit using only the public release. Verify standalone GPIO, a physical reaction to chat and a module swap. Record any undocumented steps, correct the release and retest them.
4. **Official product.** Link each shipping revision to its matching public source, assembly guide, recovery instructions and functional tests. Run the same checks on the official and independent builds.

The project is in planning. Licenses and publication timing remain open. No independent build or official product release has occurred.

## Complete builds on off-the-shelf hardware

Maintain the Arduino UNO Q and selected combinations of commercial boards as long-term reference builds alongside the optimized official Domino hardware. A complete DIY companion must be buildable without buying a Domino-designed PCB. These are planned targets. No configuration has passed physical qualification yet.

For each maintained build, publish the exact parts and board revisions, wiring, power requirements, printable mounts, software versions, installation, calibration, recovery and test results. Record required accessories and where local inference runs. Keep the personality, expression, speech, automation, robotics and desktop components independently usable wherever practical.

Community contributors can add boards and original bodies through a documented hardware interface. Each port declares its devices, supported actions, limits, dependencies and maintainer. Keep community test results distinct from project-maintained results.

### Shared companion checks

1. Build from the published files. Boot, address Domino by voice and desktop chat, and observe coordinated pixel eyes, neck motion and a response through the selected channel.
2. Observe independent activity while idle, then verify that a learned preference survives reboot. Run a local automation with the AI provider disconnected.
3. Demonstrate the reference body's lean, tilt, extension and nested sleep. Replace a front control and verify the new input. Record equivalent behavior for alternative bodies.
4. Back up identity and settings, restore them on a different supported build and verify the same preference and automation. Report hardware-specific differences separately, including radio accessories and independent processor recovery.

## Modular pricing

Offer Domino Control and Domino System separately and together as Domino Core. Candidate bundles include a DIY kit, an assembled companion and optional AI or accessory modules.

Track prototype spending, per-unit manufacturing cost and retail price separately. No price or prototype budget has been set. Cost each bundle from its parts list and assembly requirements before setting retail targets.

## Two independent boards

Each board must support power, boot, programming and recovery without the other board, a backplane or an AI module. Together they form Domino Core. Support direct stacking and a required Backplane. A standard cable link is proposed for bench use and distributed installations.

### Domino Control and the required Robotics Carrier

Domino Control is the compact, removable MCU development board. It must work on a solderless breadboard, plug into a user-designed PCB and support replacement by a compatible upgrade. Keep power, programming, recovery and direct GPIO on the module. Preserve a direct connection to Domino System without requiring the robotics carrier.

The required Robotics Carrier adds dedicated robotics connectors, signal conditioning and power distribution. Publish the module outline, KiCad footprint and symbol, pin functions, electrical limits, clearance requirements and a minimal example PCB.

### Control pin access and mounting

Maximize usable GPIO from both MCUs. Provide two extended breadboard header rows at 2.54 mm pitch, castellated edges for soldering onto user PCBs and a high-density underside expansion connector. Make a useful set of pins from each MCU accessible without a carrier.

Count unique external GPIO per MCU separately from connector contacts. Document duplicate routes, alternate functions, boot constraints, internal links and reserved pins. Compare simultaneously usable peripherals under the motion and wireless workload.

For two rows of 30 contacts, the first-to-last center span is 73.66 mm before end margins. Board length, row spacing, connector and MCU packages remain open. Compare a populated underside connector with a connector-free assembly option for flush mounting. Verify on physical samples that the headers leave jumper access on both sides, castellations seat on the host PCB and the stack mates without interference. Test GPIO from each MCU in each configuration.

### Control priorities

Stock Control must support Wi-Fi, Bluetooth, Zigbee, Thread and Matter without System, a carrier or a radio accessory. Include BLE for setup. Bluetooth Classic and simultaneous protocol combinations remain open. Target Matter over Wi-Fi and Thread.

Control must commission and operate devices, run local automations and serve as a Zigbee coordinator, Thread border router and Matter controller/commissioner without System, another computer or an external smart-home hub. Expose documented radio APIs and allow owner-written network applications and replacement firmware.

Acceptance scenario: with internet disconnected, pair a Zigbee button and a Matter-over-Thread lamp directly to Control. Bind the button to the lamp, close the setup browser and verify local operation before and after reboot. Repeat under Wi-Fi traffic while measuring motion timing. Separately run a maker-written wireless sensor application using the published interfaces.

Provide advanced USB on Control. Evaluate device modes (serial, HID, storage and networking), host operation with a keyboard, and independent MCU programming and recovery. Test each role separately before promising concurrent use. Keep specialized physical interfaces such as CAN FD, RS-485 and Ethernet available through expansion hardware.

Bench plan: use stock firmware to demonstrate local Wi-Fi access, BLE setup, a Zigbee command, a Thread data exchange and a Matter interaction on each target transport. Record network roles and equipment. Repeat supported combinations under web traffic while measuring packet loss, command latency and motion deadlines. Test USB device enumeration and host input with the peer MCU held in reset where independence is required.

Prioritize onboard Wi-Fi and direct local communication without System, a carrier or a separate wireless accessory. Combine flexible programmable I/O, precise real-time motion and sensor processing, and enough embedded computing for concurrent user programs and persistent automation.

Standard Control ships with a standalone real-time operating system (RTOS) and hosts its own local web interface. Provide a shell, filesystem, editor, scripting, program installation, task management and persistent automation without Linux, Domino System or an internet connection.

Owners can replace the entire Domino firmware, including the RTOS and web interface, with their own code. Document a wired programming and recovery path that works even when the installed application cannot boot. Custom firmware determines which services remain available.

The highest-end Control variant adds a Linux application processor alongside real-time control, using [Arduino UNO Q](https://docs.arduino.cc/hardware/uno-q/) as a computing reference. Processor, radio, RTOS implementation and cross-variant socket compatibility remain open.

### Two independently programmable MCUs

Standard Control uses two microcontrollers. Both have owner-replaceable firmware and independent boot, reset, programming and wired recovery paths. Neither needs working firmware on its peer to boot or recover.

- **Service MCU** runs Domino RT by default and owns Wi-Fi, the web interface, USB management, the shell, files and application management.
- **Robotics MCU** handles timing, direct peripheral access and motion. Owners can dedicate it entirely to their own firmware without a Domino library or handshake. Domino RT must stay usable when this MCU is blank, resetting or running unrelated code.

Support managed applications, direct access to assigned peripherals, live editing and inspection, dedicated processing resources and mixed firmware. Document pin ownership and reset states. Only offer remote access to robotics features that the active firmware exposes. Replacing an MCU image interrupts work on that MCU. Independent app updates must preserve unrelated tasks.

### Standalone motion and optional offload

Standard Control must calculate and coordinate multi-axis motion on its own while retaining flexible programmable I/O. Start with a balanced board and support interchangeable variants for specialized workloads. Document each variant's tested axis count, feedback rates, available pins and firmware requirements.

Proposed split for the supplied firmware: Control computes kinematics, generates synchronized trajectories and runs feedback loops locally. System can plan longer paths or optimize trajectories and send time-stamped segments. Control checks segment limits and freshness before execution. Define the loss-of-link response per mechanism and operating mode.

First benchmark: simulate a neck reaching forward while maintaining gaze, then retracting. Run it on Control alone and again with System planning the path. Compare pose error, inter-axis timing, missed deadlines and processor headroom under Wi-Fi load. Interrupt the link during both runs. Verify the local routine continues and the assisted run follows its configured fallback without replaying stale segments on reconnection. Repeat on a physical neck after setting motion limits and acceptance thresholds. Axis count and actuator feedback architecture remain open.

### Domino RT applications

Make Python the default editor experience. Support independently installable compiled applications, visual automation and optional assistance from a local AI provider. Offer additional language runtimes as optional packages. A saved automation must keep running after the editor closes or the AI provider disconnects.

Run multiple user applications concurrently. Owners must be able to install, start, stop, update and remove one application without reflashing, rebooting or interrupting unrelated applications. This includes preserving their hardware access, state and timing deadlines. Define isolation, resource ownership and the supported workload before selecting the MCU and RTOS.

### Physical acceptance tests

First dual-MCU bench check: keep a live browser counter over Wi-Fi and an open USB shell on the service MCU. Hold the robotics MCU in reset, flash an independent GPIO program, then release it. Verify the new output, unchanged service boot ID, continuous counter, responsive shell and no reconnect. Reverse the test with a measured periodic output on the robotics MCU while restoring the service MCU. Use unloaded outputs.

| Configuration | Physical acceptance test |
| --- | --- |
| Stock Control | With System and internet disconnected, use a browser to edit, install and run a switch-to-LED program. Inspect and stop its task from the shell, enable startup, then power-cycle the board and verify both switch states without the browser. |
| Independent apps | Run a periodic GPIO task with a sequence counter. Over local Wi-Fi, install, start, stop, restart, update and remove a second app on separate pins. Confirm its version and output change. Record the first app's counter, boot ID and externally measured pulse timing throughout. Require no restart, skipped cycles or missed deadlines. Repeat with Python and compiled apps exchanging roles. |
| Offline automation | Build a visual rule with local AI assistance, then disconnect the AI provider and close the editor. Trigger the input and verify the physical output still responds. |
| Firmware replacement and recovery | With Wi-Fi off and System absent, replace the stock image over a wired connection with a standalone switch-to-LED program built without the Domino SDK. Verify operation after removing the host and power cycling. Restore the stock image over the wire, reconnect Wi-Fi and verify the browser and shell work again. |
| Wireless Control | On Control alone, read a sensor and set an LED from a phone over local Wi-Fi with internet disconnected. Measure timing of an independent periodic output while streaming readings, losing Wi-Fi and reconnecting. Check that local automation continues and the phone reconnects without resetting Control. |
| Breadboard | Straddle the center gap and wire the switch and LED with ordinary jumpers. Verify usable tie points on both sides and access to programming and reset. |
| Custom PCB | Build a minimal third-party-style socket board from the published footprint. Run the same program without the official carrier. |
| Robotics carrier | Install Control with power off, read an encoder and exercise a servo output. Remove Control and repeat the breadboard check. |
| Upgrade | Substitute a second compatible MCU board in the same socket. Repeat the I/O checks and document any required firmware rebuild or pin mapping changes. |
| System alone | Connect a keyboard and display, boot Domino OS, edit and run a local program, reboot and reopen its source. Exercise recovery without Control. |
| Cable prototype | From System, read a switch on Control and change an LED. Restart System and verify that a separate automation on Control keeps running. |
| Direct stack | Repeat the cable test with the boards physically stacked and no cable or backplane between them. Verify access to external GPIO. |
| Required Backplane | Repeat with both boards on the backplane using the same application and firmware. Check that removing the backplane restores standalone use. |

Before designing connectors, decide which board supplies power in each mode, how independent supplies are isolated and which signals are available. Verify power paths and reset behavior on hardware. No live insertion is assumed.

## Workshop inventory

Owner-reported equipment on hand. Model variants, availability for a dedicated build and bench operation remain unverified.

| Available | First proposed use |
| --- | --- |
| Arduino UNO Q | First integrated prototype. Verify a Linux command produces an STM32-controlled output before attaching a mechanism. |
| Raspberry Pis | Alternative host for the modular build. |
| ESP32 boards | Prototype local wireless control and the web interface. |
| Arduino Nano and other Arduinos | Exercise controller communication and independent GPIO firmware. |
| Bambu Lab P1S, PLA, PLA+, ASA and other filaments including “pacf6-12” | Print a PLA fit model and tilt fixture. Confirm exact filament labels before specifying functional parts. |
| Multimeter and calipers | Check supply voltage and measure board, connector and printed part clearances. |

First parts check for “Domino, look at me”: identify any available display, servo or other actuator, compatible driver and power supply. Treat unknown inventory as unconfirmed. Size the first head mock-up around the display and measure its mass before selecting a final actuator.

## Hardware and operating system roadmap

Start with commercial development modules. The destination is a family of interchangeable Domino-designed boards, including our own processor and memory board, and our own operating system. Keep the application computer and real-time robotics functions independent of optional AI compute.

### Parallel development and first integration

Start all four tracks together. The Arduino UNO Q is the first integrated physical companion and remains a maintained DIY target. Custom hardware development can proceed before that build is complete.

| Track | First deliverable |
| --- | --- |
| Desktop software | Local chat, pixel eyes and simulated neck movement driven by one attention command. |
| UNO Q | Route that command from Linux to the STM32. Verify GPIO first, then drive the face and a single physical tilt axis. |
| Modular hardware | Use separate development boards to test the same command and independent MCU recovery. Use measured timing and pin requirements to design Domino Control and its required Robotics Carrier. |
| Mechanics | Build a tilt fixture with representative head mass. Measure travel, clearance and repeatability before adding reach and nesting. |

Proposed first shared check: type “Domino, look at me” in quiet chat. From idle, the eyes look up, the head tilts toward a fixed seated-user position, then both return to idle without speech. Use a preset for this check. Person tracking is a separate test. Record results separately for simulation, UNO Q hardware and the modular bench. Replay the same request on the custom board when available.

| Proposed stage | What to build | What to demonstrate |
| --- | --- | --- |
| P0 — Bench | Commercial controller and application computer, keyboard, display and direct GPIO | Run the bare-controller and combined workload tests below. Record results as the baseline. |
| P0-Q — Arduino UNO Q | Start the first maintained DIY build with the UNO Q and off-the-shelf peripherals. Add IEEE 802.15.4 hardware for Zigbee and Thread. | First trigger an STM32 GPIO response from Linux, then run the shared companion checks and hub tests. Qualify dual-MCU Control separately. |
| P1 — First custom board | Replace the commercial MCU board with our standalone Domino Control module before adding the required Robotics Carrier | Keep the application computer and user program unchanged. Repeat GPIO, recovery and timing tests. |
| P2 — Reference body | Modular power, controls, sensors and motion hardware | Exchange the front panel and test posture, communication and headless operation. |
| P3 — Custom computer | Replace the commercial application module with our processor, RAM, storage and power design | Boot Domino OS, reopen the saved program and repeat the workload with the same controller firmware. |

For each swap, document mounting geometry, power and signal limits, connector pinout, protocol versions and any adapter or driver needed. Test with power off during replacement. Record the exact board revisions, restore the previous module and repeat the same check in both configurations. A shared connector alone does not establish compatibility.

### Domino OS

Start on Linux with a Domino-built operating environment. The long-term goal is to build our own kernel and complete operating system from scratch for the application computer. Keep the real-time controller independently programmable throughout.

Proposed development sequence

1. On P0 Linux hardware, build the shell, editor, application launcher and robotics service. Run the standalone programming test below. Document the controller messages and saved project format independently of Linux device paths.
2. Bring up the original kernel in an emulator, then on a selected board. Demonstrate serial output, memory allocation, timer interrupts and a user process that exits back to a working shell.
3. Boot each OS on the same physical application board with unchanged controller firmware. From each shell, launch a user program that reads the same switch and drives the same LED through the controller. Check both switch states and record any rebuilds or adapters required.
4. Develop native storage, input, graphics, networking and application services. Repeat the full onboard edit, save, reboot and run test. Verify migration of a saved project, automation settings and companion identity from a backup before switching the default OS.

Keep Linux available during development and recovery. Long-term Linux support and application compatibility are undecided.

## Standalone computing and robotics

With the AI module removed and no other computer connected, an owner should be able to plug in a keyboard, open a local terminal on the supplied display, write a program, save it to the filesystem and run it against physical GPIO. Saved automations must also run headless.

The base core combines two processing roles. The application side runs the graphical interface, installable programs, local scripting, files, networking and background services. The real-time side samples sensors and encoders, coordinates multiple motion channels and monitors timing and faults. Keep both roles available independently of AI. Evaluate separate processors and integrated hardware against the same measured workload.

### First combined workload test

1. With no AI module, network or host computer, use the onboard editor to write a switch-to-LED program. Save it, run it, change the switch state and observe the LED. Reboot and reopen the saved source.
2. Exercise two control channels with simulated encoder inputs and unloaded outputs. Measure update intervals and missed deadlines with an external analyzer, first idle and then while editing, saving and running the GPIO program on separate pins.
3. Stop the foreground program and verify the independent control task continues. Set numerical timing limits from the intended robot workload before declaring a pass.

## Reference body

The starting design pairs a vintage CRT-style head with a matching early-1980s desktop computer body. The assembled robot targets 170–250 mm tall. Its articulated neck lets it stretch, lean toward an object, tilt its head independently and tuck into the torso for sleep. The torso houses the core and exposes GPIO and expansion ports.

The supplied screen and controls are interchangeable. Users can print new shells, replace the whole body and build their own hardware, software, smart-device integrations and accessories. Standard power is corded. Battery operation is an expansion.

### Display cartridges

The standard face is a 5-inch touchscreen in a removable cartridge. Let makers fit other displays using their own bezel, mounting plate, electrical adapter and driver as needed. Preserve physical controls and headless operation so a non-touch replacement remains useful.

Publish the mounting geometry, depth and cable clearance, power limits, video and touch interfaces, and display profile format. Profiles describe resolution, orientation, visible area and optional touch mapping. Leave the panel model, aspect ratio and connector open until tested on the UNO Q.

First fit check: measure the entire display assembly including the touch glass, driver board, cable exits and mounting tabs. Check bezel clearance, touch at the edges, moving mass, cable travel and nested sleep. With power off, swap to a different panel and verify the same eyes, menus and physical controls without changing companion behavior code. Recheck touch alignment when fitted.

### Vision cartridges

The [P4 wired prototype](docs/engineering/33-p4-wiring.md) uses Camera Module 2 on the UNO Q Media Carrier. The following autofocus goal remains open.

The standard assembled Domino includes one autofocus RGB camera in a removable cartridge. Offer alternative cartridges separately, including optional depth sensing. DIY builders can choose their own camera or a blank cover for camera-free operation. Mount the cartridge independently of the touchscreen and publish the mount, electrical interface and driver requirements.

Before choosing a camera, test autofocus on the UNO Q using a seated person and a nearby desk object in the same lighting. Record working distances, visible detail, refocus time and any obstruction from the bezel or torso.

Prototype check: with power off between swaps, fit two different camera modules and a blank cover in turn. Verify a live image and correct orientation with each camera, continued touchscreen and chat operation without a camera, and clearance through tilt and nested sleep.

### Interchangeable audio input

Allow owners to swap or remove the microphone module. Keep desktop microphone input and text chat available independently. Microphone count, directional hearing and environmental sound recognition are open for experiments.

## Companion behavior

Domino starts with speech, innate traits and instincts. It develops individual habits through experience with people and its surroundings, including time spent on its own. Local AI can run on removable, upgradeable compute or a user's computer.

Address Domino by name through its microphones or a computer mic, or type in desktop chat. The same companion reacts physically across all channels. Two expressive pixel eyes and body language carry speech without a mouth. Users can create faces and animations. The desktop interface supports communication and expression. Independent digital use and reconnection need a defined memory synchronization policy.

## First prototype plan

1. Using only the board documentation and the controller's standard toolchain, wire a switch and current-limited LED directly to GPIO and load owner-written firmware. Disconnect the programming computer and power-cycle the bare core on external power. Verify both switch states control the LED without a carrier, Domino SDK, AI or network. Then restore the supplied firmware through the documented recovery path.
2. With power off, exchange a front control module for a maker-built three-key panel. Verify access without opening the torso, test every input and repeat the bare-core check.
3. Send the same request through chat, robot voice and computer voice. Observe a coordinated gaze and head response on the physical unit, including a silent response to quiet chat.
4. Test a representative head mass through reach, independent tilt and nesting. Measure clearance, cable bending, stability, power-loss behavior and actuator temperature before fixing the enclosure geometry.

## Open design decisions

Start with the quiet chat and gaze test on the desktop and UNO Q. Use a preset tilt and simulated eyes until the physical display and actuator are available. Check existing parts and agree on a budget before purchases. Use prototype measurements to choose parts and dimensions.

The render establishes appearance. The three front panels, fasteners, connectors and linkage are illustrative. Controller, power limits, optional cartridge dimensions and protocol, retention method and exact joint layout remain open. No physical tests have run.

[Preliminary engineering and UNO Q bench plan](docs/engineering/08-preliminary.md)

[Iteration 02 · Live Domino command, neck study and carrier contacts](docs/engineering/09-prototype.md)

[Iteration 03 · Desktop bench, boot behavior and revised linkage](docs/engineering/10-bench.md)

[Iteration 04 · Cold boot, print guide and controller harness](docs/engineering/11-startup.md)

[Iteration 05 · Board memory, matrix eyes and tilt study](docs/engineering/12-companion.md)

[Iteration 06 · Learning from visits, feedback and the light sensor study](docs/engineering/13-learning.md)
