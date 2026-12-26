# DMO-05 · Verification and validation plan

Revision 0.2 · Qualification plan · Prototype observations in DMO-14

## First integrated demonstration M1

1. Record the software revision, body, firmware, power configuration and input route. Start with SIM, then repeat on the UNO Q with a physical display and a restrained, characterized tilt fixture. Verify an unloaded GPIO response before motion. Record a separate modular bench run.
2. Select quiet chat, clear queued actions and record idle eye position, joint position and audio state. Type “Domino, look at me” once. Save the request ID and ordered events from I01–I04.
3. Observe eyes move up, head follow toward the preset, a brief hold and return to idle without speech. Repeat the identical request ID and check for no second action. With the axis disabled, require honest unavailability.
4. Retain video, joint trace and timestamps for physical runs. Compare with the idle reference and declared angle tolerance. Preset success establishes a coordinated response only. Test dynamic tracking separately if implemented.

## Verification matrix

Use the procedure on every applicable build. Archive the indicated evidence against the requirement IDs in the register. Where a limit depends on hardware, record its numeric value and source before running the qualification trial. Without it, classify the run as characterization.

| ID | Target | Procedure and acceptance | Evidence |
| --- | --- | --- | --- |
| V01 | Complete body | Run M1. Repeat by wake phrase on both microphones. Ask a follow-up via desktop. One response per utterance, consistent context, coordinated physical and desktop expression, quiet mode silent. | Video, route and event timeline |
| V02 | Runtime and body | Start two fresh profiles with the same seed. Confirm speech on first setup. Give one repeated novel-object interactions and observe both idle. Require a traceable learned difference on later choices, developmental transition and continued learning. Repeat across seeds and perform longitudinal owner review. | Seeded histories, choice distributions, diary |
| V03 | Two hosts and two bodies | Go offline on each host, add distinct memories, delete one shared item, reconnect twice and migrate to another board. Each event appears once, deletion persists, preference and settings survive, no queued movement. | Redacted before/after exports and action log |
| V04 | Face | Measure 5-inch nominal active diagonal against panel spec. Test touch grid and edges, animate eyes during speech, load custom face, power off and exchange panel. Confirm alternate scaling and hardware navigation without touch. | Panel records, touch map, video |
| V05 | Local AI | Disconnect WAN. Converse via local host and removable compute separately. Disconnect provider. Verify fallback, independent idle activity and deterministic sensor rule. Replace the compute module and restore dialogue context. | Connection and output log |
| V06 | Privacy and access | Disable each input, revoke a client, export and erase a profile. Verify capture stops, indicators match, no default retained raw media, unauthorized access fails and exports exclude secrets. | Permission and storage observations |
| V07 | Enclosure | Measure complete height at neutral and extremes. Check accepted 170–250 mm reference range, CRT silhouette, panel reach and cord stability. Record any excursion for review. | Dimension sheet and pose photographs |
| V08 | Neck | Sweep gaze, lean, extension, retraction, tilt and nested sleep. Measure joint positions, cable clearance and obstruction response. No collision, exposed trap or unmet pose within declared limits. | CAD sweep and separate fixture results |
| V09 | Chassis | With power removed exchange equal-width controls, fit a wider panel, remove carrier, then install maker plate. Check inputs, direct GPIO access and complete shell replacement without core changes. | Fit photos and I/O table |
| V10 | Power | Characterize corded startup, peak motion and multiple supplies. Verify voltage, temperature and reverse-current limits. Repeat separately on qualified battery expansion with cord absent. | Rail traces and configuration-specific results |
| V11 | Sensors | Alternate near object and seated face, log focus and image orientation. Swap camera then fit blank. Swap and remove mic, confirm desktop voice and text still work. Recheck nest clearance. | Images, audio route and dimensions |
| V12 | Maker | Use published mechanical and electrical data to attach a custom sensor. Read directly without SDK, run local rule, then opt into AI access and revoke it. Rule must remain operational. | Independent source, wiring and readings |
| V13 | Boards | Power, boot, program and recover each board alone. Repeat one switch-to-LED application through direct stack and backplane. Restart System during a Control task and check continuity and external access. | Boot IDs, wiring and GPIO trace |
| V14 | System and Control | With WAN off edit, save, execute and reopen a program after reboot on System alone and via Control web UI. Exercise shell, files, GUI and autostart. Repeat GPIO control on Core without AI or host. | Session recording and saved source |
| V15 | Control | Verify jumpers on both breadboard sides, castellated host fit, underside mating, independent socket board and carrier. Exercise both MCUs, concurrent pin map, programmable waveform and compatible replacement. | Dimension and signal audit per variant |
| V16 | Dual MCU | Reflash B with no SDK while A serves web counter and USB. Repeat with B held reset. Reverse roles with measured B output. Require no peer restart or missed deadline. Restore each independently. | Boot IDs, browser counter, analyzer trace |
| V17 | Motion | Compare Control-alone and offloaded gaze-preserving paths. Interrupt planner and replay stale segment. Local task continues, assisted mode follows documented fallback, stale requests rejected. | Pose and timing traces |
| V18 | Radio | Exercise Wi-Fi, BLE setup, Zigbee exchanges, Thread IP, Matter over Wi-Fi and Thread, then a maker-written wireless sensor. Verify stock Control without add-ons and repeat supported combinations under load. | Device matrix and packet/latency counts |
| V19 | Hub | On isolated LAN commission Zigbee button and Matter-over-Thread lamp using Control alone. Map button to lamp. Close browser, reboot and retest without external hub. Confirm correct action while serving web traffic. | Network topology, paired device records, video |
| V20 | Ports | Verify USB serial and selected device classes, keyboard host, independent programming and a specialized expansion interface against its peer. Publish capabilities and exceptions per port. | Enumeration and loopback record |
| V21 | Development | Build equivalent Python, compiled and visual programs. Use local AI help then disconnect. Load optional runtime, inspect live state, exercise assigned direct I/O and replace firmware. Verify output and recovery. | Sources, binaries and traces |
| V22 | Concurrency | Run a counted periodic output. Over Wi-Fi install, start, stop, update and remove a job on other pins. Repeat with Python/native roles reversed and failed update. No reboot, skipped cycles or deadline misses. | External timing and app versions |
| V23 | Original OS | Boot emulator then real target. Launch isolated process, return to shell, save and reboot. Repeat Linux GPIO workload with unchanged controller, migrate state and repeat application suite. | Boot trace and parity matrix |
| V24 | Ports | Repeat complete companion checks on UNO Q and a different commercial build with no custom Domino PCB. Run components separately and implement a community adapter from documentation. | Build sheets and capability differences |
| V25 | Release | Rebuild from public source independently. Compare DIY and official features, prices and source revisions. Verify licenses, contribution path, separate board availability, replacement and recovery instructions. | Reproduction report, release manifest and cost sheets |
| V26 | Faults | On isolated fixtures simulate stale input, loss of feedback, obstruction, resource conflict, unauthorized commands and supply loss. Verify defined response, no surprise restart and deliberate recovery. | Hazard-linked stop traces |
| V27 | Recovery | Interrupt update and storage writes on disposable test data. Recover offline, verify last committed identity and known firmware. Check migrations and rejected corrupt input. | Restore log and data comparison |
| V28 | Native core | Start with no interpreter in the core image. Verify native process identity, idle progression, memory continuity, MCU feedback and recovery. Stop and replace scripting applications without interrupting core services. | Process list, image inventory, state comparison and hardware trace |
| V28 | Qualification | Exercise agreed thermal, duty, noise, stability, cable and exchange-cycle envelope on representative units. Inspect for drift, wear, exposed hazards and loss of function. Repeat V01 and V08. | Test conditions, sample IDs, measurements and residual review |

## Evidence rules

Use one record per run and configuration. Status moves from planned to pass, fail or inconclusive. A pass needs an expected result, observed result, artifact location, reviewer and matched revisions. For repeated tests report denominator, extremes and failures. Preserve failed runs and link corrective action to retest. Keep simulation, bench, assembled unit, independent replication and production records distinct.
