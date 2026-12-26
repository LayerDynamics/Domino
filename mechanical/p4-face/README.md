# P4 front camera cartridge

The right-hand camera comes out toward the operator. Both the camera plate (archived CameraPlate.step) and camera-free blank (archived CameraBlank.step) use the same keyed surround (archived CameraSurround.step). Fit one plate at a time. Two retainer envelopes (archived CameraRetainer.step) represent M2 × 6 mm fasteners on the vertical centerline. The active plate carries the original PCB with its four rear screws, lens and J1. The monitor, range sensor and light sensor stay in place.

## Changing the insert

1. Power down and disconnect external supplies. Support the head. Access the rear of J1 and disconnect the CSI ribbon before moving the plate. Do not pull the plate against the ribbon. Remove or separately secure the disconnected cable for a blank build.
2. Remove both front retainers. Move the insert straight forward along −Y. A 16 mm stroke brings the back of the connector clear of the surround face.
3. Align the locating pin at the upper left with its matching hole. Seat the flange flush. Refit the retainers. Reconnect the ribbon only on camera builds. Inspect the lead before closing the head.

The CAD fit check starts with the cable end removed. The access needed to unlock the real connector, ribbon removal, parking and strain relief remain unqualified. The visible screw profiles represent pilot cores and heads, without threads. Validate the part material, pilot size and repeated insertion life before use.

## Interface in assembly coordinates

All dimensions are mm. Forward is −Y. The mating plane is Y = −65. The 27.8 × 45 flange is centered on X = 80, Z = 199.5. Its visible surface is 1.8 forward of the mating plane. The 26.4 × 27.2 insert enters a 27.2 × 28 rounded opening with 0.4 nominal clearance per straight side. A Ø2 × 2.2 pin at X = 74, Z = 218 enters a Ø2.5 guide. Both fastener centers are X = 80, at Z = 181 and 218. The lens center remains X = 80, Z = 197. The Ø16.8 optical aperture requires a field-of-view test with the actual lens.

## Rebuild and verification

Run [p4-face.FCMacro](../../tools/p4-face.FCMacro) in a dedicated FreeCAD process. It exits that process. Set P4_BATCH=1, P4_SOURCE to an absolute Vision J1 assembly path, P4_OUT to an empty external directory, and FREECAD_USER_HOME to an isolated profile. The macro writes face.FCStd, individual STEP parts and face.log. Check the process exit code and require the final line “PASS camera and blank”.

The macro reopens the assembly, checks the active insert and alternate blank against visible fixed components, tests inverted insertion, and checks forward withdrawal and driver clearance with solid gauges. The fixed model retains estimated camera depths and the existing J1 contact assumptions. No physical or moving-head qualification follows from these static checks.

## Autofocus cartridge option · mechanical trial

Module3Plate.step (archived Module3Plate.step) retains the keyed flange, retainer holes and lens aperture of the supplied camera plate. Use this separate plate only with the standard-field [Raspberry Pi Camera Module 3 model](https://pip.raspberrypi.com/categories/1207-design-files), RP-008154-DS-1, Camera_module_3_std_model_simple.stp, SHA-256 `ecbc4b091e51f31c6186b81ad68d4205b8dceec0d90c116cd7fd699e1f1c5702`. The prototype assembly f3699d4c still fits the original camera.

1. In assembly coordinates (mm), map supplier (x,y,z) to (92.5 − y, −55.75578 + z, 211.4 − x). The lens points toward −Y and the flex exits downward.
2. Match the four X 69.5/90.5 and Z 196.9/209.4 axes. The model seats the PCB at Y −56.45682 and the screw heads at −55.78626. Verify those surfaces against a sample. The board holes accept a nominal Ø2.0 gauge on each revised axis. The original left axes gave 0.12530 and 0.09616 mm³ of interference with those gauges.
3. Keep the integrated Module 3 socket with its board. The original J1SFW model represents the other camera's socket. The simplified supplier socket overlaps the existing flex stack. Confirm the loaded receptacle and flex contact faces before changing the installed configuration.

The plate passed nominal interference checks against the board, four screw envelopes, surround and both retainers. The exported STEP reopened as one valid solid. Thread engagement, actual board surfaces, optics, flex, electrical compatibility and physical withdrawal remain open. This option is outside the staged print set.
