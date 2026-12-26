# DMO-03 · Engineering design and trade studies

Revision 0.1 · Preliminaries for CAD, electronics and software

## Mechanical work breakdown

| Assembly | Function and interfaces | First decision from evidence |
| --- | --- | --- |
| D100 | Complete unit, desk support and power entry | Compare seated sightline, controls, stability and cord drag at full scale. |
| D110 | Head, replaceable bezel, screen, autofocus camera, microphone and speaker routing | Weigh full moving assembly with fasteners and wiring. Locate its center of mass relative to pitch axis. |
| D120 | Folding neck, pivot covers, stops and harness | Demonstrate forward reach with preserved gaze, then nest without bezel contact or cable trapping. |
| D130 | Torso, structural chassis, recessed seat, board tray and ventilation | Fit UNO Q tray first. Check port and service access at both extremes. |
| D140 | Removable controls and side carriers | Try a narrow and wide cartridge, then a whole replacement plate and direct GPIO. |
| D150 | Cord entry, strain relief, optional battery interface | Check cord clearance with a fully articulated neck and stability under pull. |

Use a right-handed frame with origin at the center of the foot contact polygon, +X toward the user, +Y robot left and +Z up. Define each joint's positive direction, zero offset and parent frame in the model. Store radians and metres in motion messages, millimetres and degrees in fabrication drawings. Record conversions at the adapter boundary.

## Preliminary geometry studies

The accepted body range is 170–250 mm. Start with a 225 mm neutral mock-up (90 mm head, 35 mm exposed neck, 95 mm torso, 5 mm feet). Record nested and fully extended height separately. These proportions are adjustable. A 5-inch diagonal is 127 mm. For aspect a by b the active width is 127a / √(a²+b²) mm. A 4:3 panel yields 101.6 × 76.2 mm, a 5:3 panel 108.9 × 65.3 mm. Obtain glass, cable and PCB envelopes before cutting a bezel.

Compare folding links with a sliding extension. Start with base yaw, two link pitches, head pitch and head roll. A fixed yaw axis couples azimuth and reach. Add head yaw only if the gaze test fails. Evaluate poses at neutral, alert, lean, left and right tilt, retract and sleep. Sweep between poses as well as at endpoints. Include trapped finger access, tolerances and harness bend radius. Sleep should transfer load to a support. Verify separately what happens if power fails mid-stroke.

Calculate static torque for each joint as the sum of downstream mass × gravity × perpendicular lever arm. Include link masses. Add acceleration torque, friction and cable drag before comparing against continuous and transient actuator capability. Illustrative only: 0.25 kg at 0.06 m gives 0.147 N·m before dynamics. Measure center of mass and worst-case thermal duty. Compare restoring and overturning moments about every base edge, including accessory reach and cable pull. Set margins from measured loads and uncertainty before selecting actuators.

Use the P1S for fit coupons and a PLA volume model. Compare fit and creep on representative prints before assigning structural materials. Confirm exact nylon grade. Publish material, orientation, inserts, support strategy and dimensional inspection. Keep editable CAD, joint definitions, drawing revisions and exported meshes synchronized. A simulation pass does not qualify printed hardware.

## Electrical allocation

1. Compare wireless service MCU plus programmable-I/O MCU against a high-performance motion MCU. Test shared-radio operation against a separate 802.15.4 radio if needed. Keep both owner-programmable MCUs. Rank by measured deadlines, app memory headroom, simultaneous radio roles, exposed pins, recovery and sourcing.
2. Reserve RAM for system, networking, interpreter instances, stacks, graphics and application peaks. Log peak use during installation and wireless traffic. Reject candidates that miss deadlines or cannot recover independently.
3. Map pin multiplexing before board outline freeze. Two rows of 32 contacts span 31 × 2.54 = 78.74 mm before margins. The 64-contact idea is a study. Count power, returns, startup, debug, antenna clearance and memory separately. Compare depopulated underside and host cutout options with physical samples.
4. Budget each rail for coincident peaks by mode. Estimate input power as the sum of load voltage × load current divided by conversion efficiency per path. Measure startup, radio activity, motion reversal and compute load. Record voltage minima, heat, cable losses and reset events. Separate logic and actuator current paths. Validate isolation against multiple connected USB supplies before mating.
5. For custom System, compare removable modules before designing the processor board. Require supported memory routing rules, power sequencing, accessible boot logs and recovery, storage and display support. Derive stackup and impedance from selected parts and fabricator. Keep KiCad sources, libraries, ERC/DRC results, pin audits and inspection records together by release.

[Espressif coexistence guidance](https://docs.espressif.com/projects/esp-idf/en/latest/esp32c6/api-guides/coexist.html) motivates a radio stress test. [Matter transport overview](https://csa-iot.org/all-solutions/matter/matter-faq/) distinguishes commissioning and network transport. Verify Zigbee and Thread roles together on the exact chosen hardware.

## Software and identity design

- Separate the live face compositor, dialogue context, behavior selection, local inference, memory, hardware adapters and real-time execution. Support independent libraries and a headless mode. Render default eyes procedurally with adjustable position, blink, shape and timing. Use display profiles for rotation, scaling, touch calibration and non-touch fallback.
- Use an initial trait seed, bounded slowly changing preferences and short-lived drives. For example, log successful interactions near the keyboard, update familiarity and compare later voluntary visits. Record why a behavior won. Preserve first-day speech. Stage advancement should reflect experience and demonstrated abilities. Do not equate calendar time, random gestures or a staged script with learning.
- Proposed identity synchronization uses one identity ID and per-origin event sequences. Merge additive observations once. Keep device calibration local. Ask the owner to resolve conflicting explicit settings. Deletions outrank stale replicas. The physically attached controller alone authorizes live motion. Never replay a queued physical action after reconnection.
- Domino RT owns resource allocation in managed mode. Share sensor reads through events, reserve writers and timers, declare dependencies. Stage app updates, stop only the affected job, swap version, check health and roll back on failure. Use separate resource budgets for interpreted and native work. Prove actual isolation on the selected MCU. Direct firmware mode can replace these services.
- Start the Linux environment and robotics library in parallel. Maintain a common file format and controller contract. Bring up the original kernel in emulation with console, interrupts, memory, scheduling, user mode, syscalls and storage. Move to hardware for drivers, display, networking, applications and controller parity. Keep a known recovery image during migration.
