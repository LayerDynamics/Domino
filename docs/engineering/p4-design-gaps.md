# P4 design hold before fabrication

The motion sweep, software changes and fabrication remain on hold.

## Current J207 implementation

Follow [the live hardware notes](../../electronics/DominoP4/Head/OptionA/J207.md)
for the pin assignments. P4-J207 began as a JANALOG VIN cable task. The owner
authorized a different power input while retaining a completely stock UNO Q.
The working circuit converts the protected J207 branch on CT155 and supplies
JSPI pin 2 with regulated 5 V and pin 6 with ground. Never connect the 12 V
branch directly to JSPI. Treat the 25.15 W equivalent fixture and the 5 V
UNO Q load as separate tests. Keep the rated supply, contact aging, protection,
service access and mechanical acceptance requirements open until proven.

## Baseline before the JSPI redesign

Assembly 1b2b16a491c3, CT155 PCB 33ba4be0a1a5 and schematic edafd72ff399.
The boards are routed prototypes. The next milestone is to complete the CAD
and electrical interfaces. Do not order, assemble or energize from this record.

The 13 matching board exports establish that FreeCAD uses the same shapes as
KiCad. Both can share the same simplified model. The 27 nominal CT155 contacts
are pairs of touching shapes. The installation check uses distance and common
volume, which cannot establish engagement, retention or conductivity.

## Original design findings in priority order

1. **J207 to UNO Q VIN and J155 to ADC73.** Select actual terminated assemblies
   and prove both ends, polarity, contact ratings, insertion, lock release,
   return routing, slack, resistance and access. In tools/p4-ct155.FCMacro
   CurrentADCPlug and CurrentVINPlug are boxes measuring 4 × 5.085 × 8 and
   4.7 × 4.7 × 6.8 mm. CurrentPin4 is a cylinder 2.44 mm across by 10 mm long.
   CurrentPin7, 8, 11 and 12 are rectangular blocks. CurrentSplice has no
   selected termination detail. The 0.221 mm DSI service clearance depends
   on these approximations. Repeat the release test with actual mated parts.
2. **CT155 mounting and electrical definition.** The LEM body and routed carrier
   exist. Resolve fastener type, thread engagement, retention in the posts,
   adhesive joint, tolerances and service access. The sensor symbol defines
   all five pins as passive. Give the electrical roles and external drive
   conditions meaningful ERC coverage alongside the existing netlist tests.
3. **Replace or qualify simplified KiCad models.** Nine TE 282834-2 nominal
   models occur at HeadAKeyed J206, Startup51 J801–J804, Motor51 J701–J703
   and Panel51 J51. Motor51 C713, C714 and L701 use explicit envelope models.
   Compare supplier bodies and lands to footprints, wire entry, tool access
   and clearances before exporting and refitting. These 12 placements are a
   lower bound from model filenames. Other packages remain to be reviewed.
4. **Reconcile other installed electronics.** ControlEnvelopes represents
   Pico 2 and ESP32-C6 with three six-face solids. MCHStreamerLiteEnvelope
   is a 62 × 40 × 13 mm box. Confirm which parts belong to the current
   architecture. Replace retained allowances with populated assemblies.
   Review MiniFuse, BranchFuse, SensePin, Sense plug and mains termination
   geometry for actual contact, tool and removal space.

The review register reports 324 Q0 entries and 389 findings. These are
evidence and review gaps, not a count of defective parts. Reconcile available
supplier evidence with the register. Track remaining electrical paths and
tolerances before bench work. Preserve the hold on the 61-pose sweep.

## Closing a design issue

Record the saved revision, affected interfaces, original failure, change, repeated measurements and outstanding limits. Require independent review of the same revision before closing the issue.
