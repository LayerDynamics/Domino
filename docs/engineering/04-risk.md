# DMO-04 · Preliminary hazard analysis and failure review

Revision 0.1 · All risks open · Stock reference configurations

Use this review to plan design controls. It confers no safety approval. Reassess each changed body, firmware, accessory and power source. Identify people exposed during assembly, ordinary operation, maintenance and foreseeable misuse. Consider fingers near the sleeping recess, children or pets near cables, unattended automation and people whose voices or images might be captured.

Priority A requires closure before exposing a person or connected load to the relevant hazard. Priority B requires resolution before the affected feature is enabled for everyday use. These are qualitative triage priorities. The team has no measured occurrence rates or residual risk scores.

| ID | Priority | Failure and effect | Proposed prevention and detection | Closure evidence | Lead |
| --- | --- | --- | --- | --- | --- |
| H01 | A | Neck retracts onto a finger or cable | Guard gaps, constrain travel, detect obstruction and stop locally | V08/V26, inspect swept gaps and use instrumented surrogate, never a hand | Mechanical |
| H02 | A | Power loss drops head or releases stored energy | Mechanical support, counterbalance or brake sized to load, controlled restart | V26, restrained loss-of-power trials at worst reach and sleep | Motion |
| H03 | A | Head reach or cord pull tips base | Low mass placement, stable footprint, strain relief and payload limits | V07/V28, recorded edge moments and loaded stability measurements | Mechanical |
| H04 | A | Lost feedback, stale command or AI error drives unexpected motion | Independent bounds, watchdog, command expiry, stop path and explicit rearm | V17/V26, fault traces and measured stopping response | Firmware |
| H05 | A | Two supplies backfeed, exposed header shorts or actuator current resets logic | Source selection, keyed wiring, protection and separate load branches | V10/V26, current-limited fixture and startup traces | Electrical |
| H06 | A | Stalled mechanism or blocked vent overheats shell or electronics | Thermal monitoring, duty limits and independent cutoff where required | V28, logged temperatures relative to approved component and touch limits | Electrical |
| H07 | A | Battery expansion charges or discharges outside limits | Qualify pack, protection, charger and enclosure as one configuration | V10, separate pack review and qualified test record before use | Power |
| H08 | A | Pump or third-party mechanism runs unchecked | Bound actuation outside AI, expire requests, enforce run limits at accessory | V26, dummy load remains off after repeated or stale demand | Integration |
| H09 | B | Flash interruption or conflicting replicas lose identity | Journal, schema migration, backup, restore and explicit conflict handling | V03/V27, restore fixtures with no duplicated or resurrected records | Runtime |
| H10 | B | Unintended recording or cross-user disclosure | Capture controls, local processing, retention policy, export and erasure | V06, inspect saved data and indicators with capture disabled | Privacy |
| H11 | B | Unpaired network client or plugin reaches hardware | Local pairing, owner permissions, scoped device access and revocation | V06/V26, unpaired and revoked requests denied and logged | Platform |
| H12 | A | Application update starves real-time control | Separate deadlines, resource reservations, independent stop behavior | V22/V26, external timing during update and failed allocation | RT |
| H13 | B | Wrong cartridge or cable damages contacts | Power-off swaps, keyed mates, labels, published limits and fit checks | V09/V15, repeated fitting and inspection under magnification | Hardware |
| H14 | B | Repeated wakes or unexpected audio disrupt desk use | Quiet mode, disable unsolicited speech, adjustable activity and cancellation | V01/V02, interrupted dialogue and quiet idle observations | Interaction |

## Fault handling and review

1. Identify the configuration and the failure being evaluated. Predefine measurable limits, instrument accuracy and abort conditions. Start with simulated faults or unpowered fixtures. Never rely on Wi-Fi or voice alone for stopping motion.
2. Use independent power isolation and a restrained test article. Keep people outside the motion envelope. Stop on unexpected movement, instability, damaged wiring, abnormal heat or a missing measurement. Support gravity loads before disconnecting power.
3. Retain pre-fault state, trigger, timeline and observed response. After correction, repeat the failing condition and affected normal operations. Record residual hazard, owner, reviewer, rationale and evidence for each closure.
4. Reopen affected entries when motor, payload, geometry, driver, planner, power source or control authority changes. A change of enclosure can alter cooling, antenna performance and privacy indicators.

## Privacy and software maintenance

Stock firmware pairs locally with owner approval. Distinguish observer, developer and actuator access. Bind actions to an explicit device and session. Require deliberate authorization for firmware replacement. Retain offline owner recovery. Provide update integrity checks, visible version history, a known recovery image and an issue reporting route. Document what remains enforced if custom firmware replaces stock services.

Store credentials separately from shareable projects. Redact identifiers from support bundles. Show active microphone and camera sources including the computer mic. A disabled onboard sensor must not silently activate another source. Offer export, erase and transfer workflows before resale. Test a disconnected replica returning after erasure.

## Market readiness

Before distribution define intended users, sales regions, enclosure and radio combinations, power adapters, optional battery packs and data flows. Obtain a qualified applicability review for electrical and mechanical safety, radio and EMC, materials, privacy, battery transport, labeling and interoperability claims. Track edition, region, configuration, evaluation method, reviewer and evidence for each applicable obligation. Do not advertise certification from prototype results.

[OSHA robot hazard guidance](https://www.osha.gov/otm/section-4-safety-hazards/chapter-4) informs the hazard prompts for motion and servicing in an industrial context. [NIST IoT cybersecurity guidance](https://www.nist.gov/itl/applied-cybersecurity/nist-cybersecurity-iot-program/faqs) informs device and data review. Neither determines the applicable product classification.
