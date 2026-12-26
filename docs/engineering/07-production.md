# DMO-07 · Manufacturing, commissioning and service plan

Revision 0.1 · Preliminary process definition · No fabrication release

## Build packet per supported revision

| Area | Required output | Release comparison |
| --- | --- | --- |
| Source | Tagged editable CAD, KiCad project, linked libraries, firmware, OS, software, assets and build recipes | Rebuild on a clean machine with documented dependencies |
| Electronics | Schematics, pin table, stackup, fabrication package, drill, placements, assembly drawings, substitutions and test points | Compare revision, units, origin, pin 1 and BOM against native source and assembly preview |
| Mechanical | Parametric sources, neutral STEP, print meshes, drawings, tolerances, material, fasteners, insert and cable map | Inspect critical dimensions, collision and service access on assembled samples |
| Software | Images, build identifiers, toolchains, model sourcing, licenses, migration and recovery | Restore offline and run the reference workload |
| Quality | Fixture drawings, calibrated instruments, operator steps, first-article record and defect dispositions | Repeat measurement across operators and trace each unit |
| Owner | Setup guide, pinout, privacy controls, cleaning, supported swaps, spares and issue reporting | Independent build and recovery using only release materials |

## Procurement and cost

Start with the planning BOM. Expand each assembly into manufacturer part numbers and per-unit quantities after selection. For each quote record vendor, currency, date, volume, lead time, lifecycle, minimum order, landed cost and verified substitutes. Keep owned inventory separate from zero price. Assess replacement risk for screens, connectors, actuators, memory and radio modules. Revalidate substitutions against affected electrical, mechanical and software checks.

Track prototype cash including tools and reprints. DIY cost includes individual sourcing, fabrication and postage. Production cost per accepted unit equals total batch materials, assembly, testing, rework and scrap costs divided by accepted units, counting each expense once. Model support, packaging, distribution and margin separately before proposing modular retail prices. No budget or purchase has been approved.

## Build sequence and inspection points

1. Establish unit ID, exact build profile and parts revisions. Inspect incoming PCBs, prints, cables and connector orientations against drawings. Quarantine mismatches.
2. Inspect the unpowered board for incorrect parts, shorts and mechanical interference. Log supply limits from the reviewed power plan. Bring up logic on a current-limited fixture with actuators isolated. Record rail, reset and boot readings before connecting devices.
3. Program and recover each processor independently. Check memory, serial links, radio, I/O, display, touch, camera and audio at bench level. Retain image versions and individual test results.
4. Dry-fit frame, tray, display, controls and sensor cartridges. Measure the assembled head and verify mass, cable slack, fastener clearance and access. Verify the mechanical sleep support before releasing gravity loads.
5. On a restrained fixture establish joint zero, direction, travel and stop behavior. Check one axis before coordinated motion. Route the harness, fit guards and repeat the whole sweep at bounded speed. Use limits from the approved build drawing.
6. Register calibration to the unit and assembly revisions. Test idle, quiet attention, voice, sleep, wake, local automation, recovery and sensor disable controls. Reject incomplete results. Clear all factory identities, pairings and test data before shipment.

## Calibration record

Record unit, tool ID, tool accuracy, ambient conditions, firmware and operator. For each joint retain sensor raw reference, sign, scale, offset, working range, maximum tracking error and repeatability across both approach directions. For the screen retain orientation, crop and grid error. For camera retain mounting transform, focus targets and working distances. Log microphone source, playback level and echo test result. Recalibrate affected assemblies after replacement. Keep calibration out of portable identity backups.

## First use and service

The eventual quick start should identify the exact approved supply, show clearance around the neck, provide a local pairing method and explain how to mute inputs and stop motion. Confirm the owner can start in quiet chat with sensors disabled. Demonstrate “Domino, look at me” and explain which provider runs speech. Offer backup before first upgrade.

| Symptom | First distinguishing check | Action and recheck |
| --- | --- | --- |
| No response | Compare rail and boot records with actuator branch isolated | Stop on electrical anomaly. Restore known image if power is verified. Repeat cold boot. |
| Eyes move, neck still | Inspect I03 response, pose validity and inhibition reason | Keep drive inhibited until calibration and clearance are verified. Repeat fixture test. |
| Automation stops with browser | Check installed task, startup policy and provider dependency | Remove unintended session dependency. Retest offline and after reboot. |
| Camera absent | Check device profile and deliberate removal status | Preserve privacy choice. With power isolated inspect connector and retest V11. |
| Duplicate replies | Compare source and request IDs across microphone routes | Restore one active capture route and rerun V01. |
| Failed transfer | Compare schema, origin sequence and backup checksum | Preserve originals. Restore into isolated test profile and compare V03. |

## Maintenance and release feedback

Inspect strain relief, wear, joint play, vent blockage and panel retention before reuse after servicing. Derive maintenance intervals from D11. For repair isolate all supplies including expansion batteries, support the head and record replaced revisions. Retest affected hazards and functions. For resale erase credentials, paired networks and identity after optional export. Separate battery and electronics handling according to the applicable local disposal process.

Release notes list supported builds, known limits, fixed defects, migration steps, recovery version, tested substitutions and remaining risks. Track returned unit revision, symptom, frequency, reproduction and corrective action. Suspend affected distribution if a credible hazard appears until assessed and dispositioned.
