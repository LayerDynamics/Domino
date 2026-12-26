# DMO-02 · System architecture and interface control

[DMO-16](16-layout.md) defines the required eight operator areas, source ownership and dual-MCU qualification. Full functionality in each area is required for the product. The prototype coverage column records remaining work.

Revision 0.2 · Proposed allocation · Logical interfaces only

## Core and application boundary

Python is the primary scripting interface for users. The core owns hardware access, identity persistence, scheduling, learning and app supervision through native code. On P0-Q, Rust implements Linux companion services and C++ implements STM32 firmware. This implementation choice leaves future ports open. The desktop and optional scripting applications communicate through versioned commands. Neither owns durable state. Keep real-time motor and fault handling on Control. The Linux prototype does not qualify Domino RT.

## Configuration boundaries

| Build | Application side | Physical control | Evidence boundary |
| --- | --- | --- | --- |
| SIM | Desktop runtime, local AI and virtual face | Simulated joints and devices | Behavior and command semantics only |
| P0-Q | Owned Arduino UNO Q, Linux application side | Its STM32 and commercial peripherals | First complete DIY path. Add compatible 802.15.4 hardware for mesh work. |
| P0-M | Raspberry Pi or workstation | Separate service and robotics development boards | Compare processors, links and startup dependencies |
| Control | MCU-A, Domino RT and radios | MCU-B plus required Robotics Carrier | Test web apps, hub and real-time execution without Linux |
| System | Standalone application computer | Local I/O or supported external controller | Must boot, edit and recover alone |
| Core | System joined to Control | Direct stack or backplane | Reuse the same control applications in each arrangement |
| Official | Core plus reference body, optional AI module or local host | Custom electronics | Compare companion behavior with P0-Q |
| Community | Declared hardware profile | Port-specific drivers | Publish maintainer and tested feature subset |

A future Q-class Control variant adds Linux. The commercial UNO Q remains a separate DIY build. See the [Arduino hardware reference](https://docs.arduino.cc/hardware/uno-q/) for the board architecture. Read the exact board revision and pinout before wiring.

## Behavioral contract

A user says “Domino, look at me” or sends text. The interaction service assigns one request ID, chooses a reply channel, resolves dialogue context and issues an attention intent. The expression service schedules the eyes, desktop representation, optional voice and a bounded head pose. The robotics controller reports actual completion or a reason for refusing motion. An absent body can express the intent digitally. Never report simulated motion as physical completion.

| State | Entry | Behavior and exit |
| --- | --- | --- |
| Boot | Power or restart | Read identity and device inventory. Keep motion inhibited until position, limits and profile are valid. |
| Idle | Ready, no foreground request | Update drives and select permitted exploration, rest or interaction. Quiet mode suppresses unsolicited audio. |
| Attending | Wake phrase, typed message or event | Orient eyes before posture. Merge duplicate microphone detections. Preserve follow-up context. |
| Responding | Response ready | Match gaze and posture to meaning. Cancel speech on interruption. Return to idle when outputs settle. |
| Resting | Low activity or explicit sleep | Check clearance, fold and confirm support before relaxing drive. Continue configured background jobs. |
| Degraded | AI, sensor or link loss | Advertise missing capabilities. Continue supported local tasks. Revalidate capabilities before resuming. |
| Fault | Limit, feedback or power fault | Inhibit affected actions, retain reason, require deliberate recovery and verified pose. |
| Service | Owner requests maintenance | Park when possible, isolate affected energy sources before swaps, then enumerate and recalibrate. |

Stock priority order is fault handling, local stop, owner commands, authorized automation, then discretionary behavior. A conflict returns a visible busy or unavailable response. A third-party firmware image may change these guarantees.

## Interface register

| ID | Producer → consumer | Contract | Failure handling |
| --- | --- | --- | --- |
| I01 | Desktop, microphone or extension → interaction service | Request ID, source, identity, input, reply route, quiet flag | Deduplicate. Do not send unrequested audio. |
| I02 | Behavior → expression adapters | Intent, gaze target frame, intensity, duration, start time | Map unsupported expressions to neutral or text. |
| I03 | System or service MCU → robotics MCU | Version, boot session, sequence, deadline, coordinate frame, bounded pose or trajectory and units | Reject unknown frames, stale commands and limit violations. Never replay after reset. |
| I04 | Robotics MCU → service MCU | Acknowledgment, measured state, timestamp, fault, supported operations | Mark missing feedback unknown. Keep local control independent of UI. |
| I05 | Peripheral → device registry | ID, version, resources, actions, readings, limits, calibration | Passive parts accept manual setup. Do not energize unknown loads on insertion. |
| I06 | App → runtime | Package, target ABI, dependencies, resources, privileges, autostart policy | Stage changes, reject conflicts, retain prior version until healthy. |
| I07 | Runtime ↔ identity store | Schema, event ID, origin and sequence, observed time, preference change, deletion markers | Journal writes, reconcile idempotently, quarantine unreadable data. |
| I08 | Local provider ↔ cognition | Provider capabilities, request ID, bounded context and reply, proposed tool arguments | Timeout, cancel or report offline. Verify permissions before executing actions. |
| I09 | Control ↔ accessories and carriers | Electrical profile, bus, pin ownership, current allowance and boot states | No assumption of hot insertion. Validate direction and supply before use. |
| I10 | Control ↔ local networks | Device identity, network role, supported endpoints, local rule and event | Expire stale readings. Preserve local manual control and report link loss. |

## Proposed first integration fixture

One logical request and one physical outcome. Field names are provisional. The example uses a pose alias so a desktop test cannot inadvertently define a servo angle.

```json
{"version":1,"id":"m1-001","source":"desktop","intent":"attend","target":"seated_user","quiet":true}
```

Record events in order: received, accepted, eyes_started, tilt_started, settled, idle. Capture the measured joint position when available. On an unavailable axis emit unavailable instead of settled. Duplicate the request ID during the test and expect one movement. Treat the preset as a staging aid. Tracking a moving person needs a separate observation and consent model.

## Mechanical and electrical boundaries

The torso carries load through a frame. Removable cosmetic panels and display adapters should not carry the neck moment. Separate head, panel and compute mounting datums. Publish mating drawings, coordinate origins, insertion paths, cable slack and blocked volumes per revision.

Allocate reset, boot, debug and storage resources separately for each MCU. Document the power source and unpowered state of each cross-domain signal. Start with cabled links and unloaded endpoints. Compare SPI, UART and independent debug access against available pins. Keep application-specific connector dimensions open until prototype measurements.

For every physical interface release a pin table with connector, contact, net, direction, voltage range, reset state, pull, current limit, signal owner, alternate use, mate and orientation. Attach the source schematic revision. Do not infer a pinout from the render.
