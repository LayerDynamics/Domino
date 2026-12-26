# DMO-17 · Functional acceptance register

DMO-01 and traceability.csv remain controlling, including their physical qualification levels. DMO-05 procedures supplement each row. The original Control tools, native application lifecycle, local-first companion and owner override apply together. DMO-16 prototype coverage is historical. Source and menu checks cannot close a row.

For each row open the named control in the section heading, record initial state, perform the action, independently observe the result and repeat after the indicated failure. Restart the owning process for durable data. Repeat against actual hardware for device claims. SIM evidence applies only to the modeled device. All targets remain open until their verification record explicitly establishes coverage. Current software includes the native runtime, desktop, simulated devices, controller interfaces and portable application paths. Physical manufacturing and a future custom kernel have separate V23–V26 gates. Neither delays current software.

ID | Desktop tool | Required implementation and dependencies | Action and independent observation | Failure and recovery | Verification
---|---|---|---|---|---
C1 | Personality | Onboard native traits, learned weights and developmental stages | Compare equal seeds after divergent feedback and idle choices | Reject stale signals, recover after cooldown | V02, longitudinal comparison
C2 | Memories | Durable episodes, retrieval, deletion and migration | Teach, restart, recall, delete and reconnect twice | Interrupted writes preserve last good identity | V03 V06, inspect exported profile
C3 | Expressions | Custom faces, display and body routing across inputs | Send quiet gaze, observe eyes then pose then return | Missing actuator must preserve eye response, retry once | M1 V01 V04, trace and display
C4 | Activity | Autonomous drives, habits and logging | Close UI, reopen, compare spontaneous decisions | Duplicate input does not count twice, recover after offline | V02, service log
R1 | Servo Controller | Calibrated command and feedback driver | Change speed and target, sample progress and settled position | Reject limits, stall, clear and re-command | V17, time series
R2 | Motor Controller | Direction, drive, stop and bounded acceleration | Reverse and brake, compare measured velocity | Lost power stops drive, require new command | V17, shaft trace
R3 | Motion Sequences | Save, replay, cancel coordinated joint paths | Observe ordered motion and completion only at tolerance | Interrupt planner, reject stale segment and resume safely | V17, replay and compare
R4 | Encoder Monitor | Shaft sampling, velocity and zero reference | Drive motor and plot ticks and speed, reset baseline | Disconnect, mark invalid, reconnect | V17, independent shaft comparison
R5 | Calibration | Persist joint offsets, home and bounds | Reboot, command home and verify raw versus corrected angle | Invalid range preserves last calibration | V17, boundary sweep
G1 | Digital I/O | Pin mapping, modes and ownership | Route output to input and verify both levels | Contention fails, release then reuse | V12 V15, loopback
G2 | Analog Monitor | Sample ADC, plot volts and counts | Sweep source, inspect conversion and history | Reject overrange then resume | V15, compare reference
G3 | PWM Generator | Frequency and duty generation | Capture edges at two duty cycles | Pin conflict, release and retry | V15, independently sample period
G4 | I²C Devices | Discovery and register transactions | Scan, write and read changed register | NACK on unplug, reattach and scan | V12, bus transaction
G5 | SPI Devices | Configured chip select and duplex transfer | Program peripheral and read at another transaction | Reject invalid mode or address, retry | V20, byte comparison
G6 | UART Terminal | Framed serial exchange | Configure baud, send command, inspect peer response | Framing mismatch then resync | V20, timed traffic
A1 | Rules | Persistent local condition/action engine | Trigger by sensor with AI and browser closed, observe output | Invalid program preserves active rule | V12 V19, restart and replay
A2 | Events | Routed events and subscriptions | Publish to two rules and inspect outputs | Unmatched event has no action, bind and retry | V12, event log
A3 | Timers | Periodic monotonic scheduling | Measure output edges and cancellation | Stop, resume, no queued burst | V22, clock trace
A4 | Scheduled Tasks | Durable time-based triggers | Schedule, restart and observe exactly one execution | Reject past time, avoid stale motion | V14, timestamp and count
M1 | Connected Devices | Hotplug inventory and capabilities | Connect, discover and detach peripheral | Address collision leaves existing device reachable | V12, scan and access
M2 | Installed Drivers | Driver lifecycle and binding | Install, bind, read supported data and unload | In-use removal denied until detached | V12, transaction
M3 | Configuration | Persist per-device settings | Change gain, re-read known input after restart | Disable access, re-enable preserving settings | V12, differential reading
P1 | Installed Apps | Concurrent independent package lifecycle | Install two, update and remove one as other continues | Failed update preserves running version | V22, independent output timing
P2 | Scripts | Built-in scripting, storage and hardware access | Edit save run reopen, observe assigned I/O | Syntax failure with no partial output, correct and rerun | V14 V21, Python plus native
P3 | Developer Tools | Local terminal, files, compiler, debugging, visual and AI assistance | Build deploy inspect and stop equivalent programs | Bad build retains last runnable app | V14 V21, offline workflow
I1 | Compute Modules | Provider selection and failover across host and removable compute | Switch target, preserve context and independent control | Unplug, fallback then reconnect | V05, route trace
I2 | Local AI Providers | Real local inference with conversation context | Converse offline, follow up and verify memory | Missing model reports failure, restore and retry | V05, model output
I3 | Speech | Local wake, transcription, synthesis, cancellation and mute | Address via both mics, hear one synchronized response | Disable input and reject false wake, resume | V01 V06, audio trace
I4 | Vision | Camera or frame capture, processing, permission and observation | Move object and inspect detection coordinates | Revoke input, no retention, reconnect | V06 V11, known scenes
S1 | Storage | Capacity, file management, durable backup and recovery | Save export restore and compare state | Corrupt input rejected, restore known good | V03 V06 V14, restart
S2 | Power | Rail readings, loads and safe control | Change load compare current, power cycle | Overload inhibits motion, clear before restart | V10, rail trace
S3 | Connectivity | Independent links, local hub and radios | Reconnect, verify traffic and standalone automations | Drop peer without resetting service | V16 V18 V19 V20, network trace
S4 | Firmware | Separate images, flash, backup and wired recovery | Replace B while A serves, reverse and restore | Reject wrong image, recover without network | V16 V21, boot and continuity logs
S5 | Diagnostics | Live device health, faults, logs and recovery | Inject fault, inspect subsystem and recover | Offline data marked stale, refresh on reconnect | V16 V17, fault log

See [DMO-18](18-results.md) for observations, evidence boundaries and outstanding work by criterion.
