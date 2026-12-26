# DMO-06 · Development plan and decision register

Revision 0.1 · Planning baseline · No purchase or release authorization

## Work in parallel

| Track | Start with | Integrate when | Exit evidence |
| --- | --- | --- | --- |
| Desktop | Local text entry, one identity, animated eyes and simulated tilt | I01–I04 events observable | M1 replay including unavailable axis |
| UNO Q | Inventory exact board, power, software and recovery. Route Linux to onboard MCU using an unloaded indicator. | Physical display and driver identified | Gaze response on display and measured tilt |
| Modular | Identify available ESP32 and Nano variants. Prototype command and reset independence. | Electrical levels and timing instruments confirmed | V16 and V22 traces with recorded limits |
| Mechanical | Measure head envelope, print bezel and weigh moving assembly | Single-axis fixture review complete | Pose, current, temperature, noise and load measurements |

The first command is “Domino, look at me” in quiet chat. Run the same request at each integration checkpoint. Escalate from simulated to unloaded, restrained and integrated hardware only with relevant risks controlled. Existing equipment and unknowns are tracked in the [workshop inventory](../../README.md#workshop-inventory).

## Review milestones

| Review | Entry | Evidence for exit |
| --- | --- | --- |
| Requirements | Owner decisions collected | Traceable product baseline, variant boundaries, derived concerns separated |
| Preliminary design | First platform identified | M1 simulation, UNO Q I/O path, drawing envelopes, risk plan and trade studies |
| Detailed design | Measured component candidates | Native schematics and CAD, clearance sweeps, thermal and power estimates, firmware recovery and reviewed limits |
| Engineering validation | Prototype articles available | Core function and fault tests, controlled revisions and tracked defects |
| Design validation | Representative integrated design | Independent DIY build, use-case review, measured performance and closed release risks |
| Production validation | Stable production configuration | Pilot build, test fixture repeatability, yield and rework history, matching published source |
| Release and maintenance | Supported versions identified | Recovery, spares, documentation, market review, update support and issue response |

Apply milestones per configuration. A commercial-board release need not wait for custom silicon integration or the original kernel.

## Decision and measurement register

All entries open. The named lead is a discipline, not an assigned individual. A study value is an experiment input. Freeze acceptance limits and sampling plans before running qualifying trials.

| ID | Decision and lead | Resolution method and decision point | Affected checks |
| --- | --- | --- | --- |
| D01 | Display, optics and hearing · Integration | Inventory parts and compare 4:3 and wider 5-inch panels on UNO Q. Measure focus, touch errors, frame rate, audio intelligibility and mass before head CAD. Mic count, directional hearing, depth and touch beyond the screen remain optional. | V04/V11 |
| D02 | Geometry and actuators · Mechanical | Mock up desk reach and folded volume. Weigh head, compare linkage travel, torque and backlash. Agree numeric pose and repeatability bands before actuator commitment. | V07/V08 |
| D03 | Motion workload · Controls | Derive axes and rates from the neck. Sweep the suggested 6–8 axes and 1 kHz feedback workload as stress experiments. Measure worst deadline error, load and noise before selecting MCU-B. | V17/V22 |
| D04 | Memory and compute · Firmware | Benchmark web service, Python, compiled tasks and storage under simultaneous load. Record stack peaks and recovery. Select RTOS, memory and processor from measured headroom. | V14/V16/V21/V22 |
| D05 | Network and USB · Electrical | Compare shared radio and dedicated mesh coprocessor. Measure loss, latency, concurrent role limits, USB modes and pin cost before PCB freeze. Resolve Bluetooth Classic and optional wired PHY choices. | V18/V19/V20 |
| D06 | Pins, board and carrier · PCB | Build pin allocation and fit coupons. Test one wide and two narrow modules. Compare latch, captive screw and removable plate. No mandatory pitch or hot-swap assumption. | V09/V13/V15 |
| D07 | Power and heat · Electrical | Measure idle, startup, worst simultaneous loads, dropout and unpowered paths. Establish rail, current, temperature and protection limits before integration. Qualify battery separately. | V10/V26/V28 |
| D08 | Personality and privacy · Experience | Compare seeded sessions and repeated owner interactions. Decide retention, conflict resolution, quiet defaults and voice after reviewing actual behavior. | V01/V02/V03/V06 |
| D09 | Cost · Product | Confirm missing inventory, quote by build and agree prototype spend before any purchase. Keep prices open until volume and test yield are known. | V25 |
| D10 | Licensing and distribution · Release | Audit dependencies, asset rights, hardware and software license choices, supported regions and claims before publication or sale. | V24/V25/V28 |
| D11 | Durability · Quality | Define expected daily hours, articulation and swap counts, maximum payload, environment and service life. Translate into cycle, noise, tip, aging and thermal tests before validation. | V07/V08/V28 |
| D12 | OS migration · Platform | Compare device support, developer workflows and recovery between Linux and native builds before deciding compatibility window. | V14/V23 |

## Configuration and change control

Use stable identifiers for requirements, assemblies, interfaces, hazards and checks. Baseline each tested combination by board revision, BOM revision, CAD revision, firmware image, OS, app versions, model and calibration. A new revision includes the reason, affected IDs, compatibility, migration or rollback and retest set. Keep superseded results associated with their original hardware.

For a defect, capture expected and observed behavior, exact reproduction, affected build and potential harm. Contain the issue, identify the cause, implement the correction, replay the original case and check neighboring functions. Close only with linked evidence. Reopen the underlying requirement if a change breaks an accepted behavior.
