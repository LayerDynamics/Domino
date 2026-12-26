# DMO-16 · Native source and operator interface

The requested source tree and the operator interface describe different views of the same product. Use the repository root as the Cargo package. The local desktop is a client of the UNO Q. Control must eventually serve its own development UI with System and desktop disconnected.

## Ownership

| Source | Responsibility and build state |
|---|---|
| platform | Rust core CLI, clocks, companion service, router RPC, matrix adapter and application manager. C heartbeat codec. |
| companion | Personality state, durable storage, history and weights, idle behavior, light qualification, matrix expression mapping and categorical sampling. Sampling has no language model. |
| firmware | C service tick and transport interface, C++ motion preview and sensor driver, board definitions and target selection policy. Only the UNO Q sketch is currently a board firmware image source. |
| system | Rust initialization and state lock, Docker supervision, bridge readiness and package operations. Linux deployment uses a shell installer. The kernel folder records future work. |
| desktop | Rust HTTP server bound to loopback with a per-process token and fixed commands. HTML and JS compile into the binary. Rebuild after changing either. |
| sdk | C and C++ heartbeat API, Rust command list and attention recognition, optional Python board status reader. These are initial interfaces, not full SDKs. |
| applications | Native and script counters with C example and build notes. |
| simulation | Rust quiet attention trace with optional axis, duplicate and unsupported input cases. |
| electronics, mechanical | Electrical studies, engineering calculations, physical fixtures and printable assets. |
| tools, tests | Board launch clients, diagnostic probes, C/C++ checks and historical Python comparison implementations. |

## Operator contract

See [DMO-18](18-results.md) for the tested subset of each area.

| Area | Required surfaces | Current desktop coverage |
|---|---|---|
| Companion | Personality, Memories, Expressions, Activity | Live profile, feedback, events and matrix controls |
| Robotics | Servo Controller, Motor Controller, Motion Sequences, Encoder Monitor, Calibration | Simulated servo and motor feedback, paired pitch and yaw paths, geometry and calibration |
| GPIO | Digital I/O, Analog Monitor, PWM Generator, I²C Devices, SPI Devices, UART Terminal | Virtual wiring, analog and PWM sampling, register and serial peers |
| Automation | Rules, Events, Timers, Scheduled Tasks | Rules, events, timers and scheduled jobs in the device service |
| Modules | Connected Devices, Installed Drivers, Configuration | Virtual inventory, two built-in driver types and gain configuration |
| Applications | Installed Apps, Scripts, Developer Tools | Board Studio, sandboxed packages, command scripts and logs |
| Intelligence | Compute Modules, Local AI Providers, Speech, Vision | Desktop inference, local speech and centroid detection |
| System | Storage, Power, Connectivity, Firmware, Diagnostics | Board status plus simulated files, power, link and boot programs |

## CTRL-03 / V16

MCU-A must run Domino RT, local networking and the development interface even if MCU-B is absent, erased, resetting or running arbitrary owner code. Both require separate build, flash, boot, reset and wired recovery paths. No peer heartbeat, board registration, AI or backplane is required for service operation. Support full firmware replacement on either MCU. Never infer permission to actuate from connectivity.

The candidate ESP32-C6 and Pico 2 UART map follows [the worksheet](../../electronics/bench_link.csv). The experimental six-byte frame carries DM, version 1, boot tag, sequence and CRC-8 polynomial 0x07 with zero seed. Timeout is 1500 ms. This is a best-effort presence hint. It does not authenticate the peer. The nonblocking transport must frame incoming bytes and bound processing time. The host test injects complete frames and counts network callbacks. Boot target selection is a policy function only.

For physical acceptance, monitor network requests and service uptime while erasing, programming, running unrelated code on and resetting B. Verify A stays connected and unrelated applications continue. Recover B over its own wired path with no working firmware. Repeat programming and recovery on A while B keeps its independent workload. Verify separate reset lines, absence of back-power and shared pin contention on the actual electronics. Record images, reset causes, traffic and missed deadlines. The UNO Q Linux/STM32 prototype cannot close this test.
