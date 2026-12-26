# DMO-01 · Product and system specification

[DMO-16](16-layout.md) defines the required eight operator areas, source ownership and dual-MCU qualification. Full functionality in each area is required for the product. The prototype coverage column records remaining work.

Revision 0.2 · Design input · Native core boundary

## Purpose and boundaries

Domino is a general-purpose robotics computer delivered as a desk companion. A maker can keep the creature, write a new application, or remove the body and use the electronics in a different machine. A companion owner can raise the same individual across hardware changes. The desktop app is a communication and development surface. Controlling the user's computer is outside the default experience.

![Early P4 drive layout](domino-p4-drives.png)

The image establishes industrial design direction. Its joints, connectors, fasteners and internal clearances have no dimensional authority.

## How to read the baseline

Each row is a requirement. Read the obligation after “the specified configuration shall”. Product rows record owner decisions. Engineering rows are proposed derived requirements for review. Future rows describe committed later capabilities, outside the first prototype. Check IDs refer to DMO-05. Each pass applies only to the tested configuration and revision. A missing limit or absent measurement prevents a pass on the affected claim.

## Companion and identity

| ID | Class | Obligation | Check |
| --- | --- | --- | --- |
| LIFE-01 | Product | Begin with innate traits and instincts. Initiate activities without prompts and develop individual habits through interaction with people, objects and the environment. | V02 |
| LIFE-02 | Product | Show observable developmental stages, individual preferences and continued learning. Understand and speak natural English on first activation with a configured local provider. | V02 |
| LIFE-03 | Product | Preserve identity, memories and development through restarts, upgrades and migration to another supported body. | V03 |
| LIFE-04 | Product | Present one companion across connected physical and desktop sessions and allow each to operate separately with available resources. | V03 |
| UX-01 | Product | Accept “Domino” followed by natural speech through onboard or computer microphones and accept desktop text. Carry context across channels. | V01 |
| UX-02 | Product | Coordinate physical reactions with desktop expressions, voice and text regardless of input channel when the body is available. Respect silent replies. | V01 |
| UX-03 | Product | Use two expressive pixel eyes without a default mouth. Use gaze and body language during speech. Allow owner-created faces and animations. | V04 |
| AI-01 | Product | Support local inference on replaceable, upgradeable compute or the owner's computer. Require no cloud account, subscription or internet for local use. | V05 |
| AI-02 | Product | Keep embedded behaviors and installed local automation available when AI disconnects. Allow explicit integration of user-created tools. | V05 |
| DATA-01 | Engineering | Expose capture state and local controls to disable input, inspect or delete saved experiences and export identity. Keep raw audio and video transient by default. | V06 |

## Physical platform

| ID | Class | Obligation | Check |
| --- | --- | --- | --- |
| BODY-01 | Product | Fit the reference body in the 170–250 mm height target. Pair a deep rounded CRT-style head with a similarly sized vintage computer torso, approachable early-1980s styling and modern modular detailing. | V07 |
| BODY-02 | Product | Provide independent head orientation, lean, extension, retraction, sideways tilt and nested sleep with the head tucked into the torso. | V08 |
| BODY-03 | Product | Support printable replacement shells, complete body changes, accessible GPIO, ports and interchangeable physical controls. | V09 |
| BODY-04 | Product | Use corded power as standard. Permit fully cordless operation through optional battery expansion. | V10 |
| FACE-01 | Product | Supply a removable 5-inch touchscreen. Support custom panels and bezels, non-touch alternatives, physical controls and headless use. | V04 |
| FACE-02 | Product | Supply one independently removable autofocus RGB camera. Support alternative vision cartridges including optional depth and camera-free builds. | V11 |
| FACE-03 | Product | Provide an interchangeable microphone assembly and onboard voice output. Allow microphone-free operation with desktop input. | V11 |
| MOD-01 | Product | Provide optional variable-width interchangeable modules across compatible bays and removable carriers including the front interface. Support custom panels and direct wiring outside this format. | V09 |
| MOD-02 | Product | Document mechanical, electrical and software interfaces for independent bodies, arms, sensors, accessories, automation and smart devices. | V12 |

## Computing and electronics

The reference robot includes both the Backplane and the Robotics Carrier as mandatory hardware. Direct stacking, independent board operation, owner wiring and third-party carriers remain supported. Each configuration requires its own acceptance evidence.

| ID | Class | Obligation | Check |
| --- | --- | --- | --- |
| CORE-01 | Product | Allow independent power, boot, programming and recovery of Control and System. Support direct stacking and a required Backplane to form Core. | V13 |
| CORE-02 | Product | Operate System as a standalone computer with keyboard, display, shell, editor, local storage, applications and networking. Run owner code on Core without an external computer or AI. | V14 |
| CTRL-01 | Product | Make Control a removable, upgradable breadboard development board with extended 2.54 mm header rows, castellations and high-density underside expansion. Support custom PCBs and a required Robotics Carrier. | V15 |
| CTRL-02 | Product | Maximize usable GPIO from both MCUs and expose flexible programmable I/O. Publish simultaneous-use and pin ownership limits. | V15 |
| CTRL-03 | Product | Provide two independently programmable MCUs. Keep service MCU-A online while MCU-B runs arbitrary owner firmware. Provide independent boot, reset and wired recovery in both directions. | V16 |
| CTRL-04 | Product | Calculate coordinated multi-axis motion and feedback locally. Accept optional intensive planning from System while keeping real-time execution local. | V17 |
| CTRL-05 | Future | Support interchangeable specialized Control variants including a top configuration with UNO Q-class Linux and real-time computing. Declare any required adapters. | V15 |
| NET-01 | Product | Provide Wi-Fi, Bluetooth with BLE, Zigbee, Thread and Matter on stock Control without buying radio accessories. Expose programmable radio interfaces. | V18 |
| NET-02 | Product | Commission and operate devices as a standalone local hub with Zigbee coordinator, Thread border router and Matter controller roles. Retain automation without System or another hub. | V19 |
| NET-03 | Product | Provide advanced USB device and host operation, programming and debugging. Support specialized wired communications through expansion. | V20 |

## Software, ownership and lifecycle

| ID | Class | Obligation | Check |
| --- | --- | --- | --- |
| RT-01 | Product | Host Domino RT on Control with real-time scheduling, Wi-Fi web UI, terminal, editor, files, live inspection, task management and installed applications. | V14 |
| RT-02 | Product | Provide Python as the primary built-in scripting interface for makers. Support independently loadable native C and C++ applications, visual automation, local AI assistance and optional language runtimes. Permit direct peripheral access, dedicated processing and complete firmware replacement. | V21 |
| RT-03 | Product | Run concurrent applications. Install, start, stop, update and remove one without interrupting unrelated jobs, rebooting or reflashing the board. | V22 |
| RT-04 | Product | Implement scheduling, hardware communication, application control, behavior, learning and identity storage as compiled native services. Core operation must remain independent of Python, desktop clients, language runtimes and AI providers. | V28 |
| OS-01 | Product | Build an original operating environment on Linux first, including shell, services, hardware management, development tools and graphical applications. | V14 |
| OS-02 | Future | Develop an original kernel and operating system from scratch for the application computer. Preserve independent robotics operation and migrate projects and identity. | V23 |
| PORT-01 | Product | Maintain a complete Arduino UNO Q build and selected alternative off-the-shelf combinations alongside optimized custom electronics. Allow independent software components, custom targets and community ports. | V24 |
| OPEN-01 | Product | Release the complete project as open source after private prototyping. Enable independent manufacture, repair, modification, contribution and operation with the same core features as the official build. | V25 |
| OPEN-02 | Product | Offer assembled units and modular pricing with separate Control and System boards, upgrades and accessories. Track DIY, prototype, production and retail costs separately. | V25 |
| ENG-01 | Engineering | Bound stock motion and actuator actions independently of learned behavior. Prevent stale, conflicting or unauthorized requests from driving outputs. | V26 |
| ENG-02 | Engineering | Preserve validated data through failed updates and power interruption. Provide local recovery independent of network services. | V27 |
| ENG-03 | Engineering | Qualify the assembled product for defined loads, environmental conditions, service cycles and foreseeable misuse before release. | V28 |
