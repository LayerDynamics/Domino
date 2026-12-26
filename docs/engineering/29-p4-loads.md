# P4 static loads and counterbalance

**Earlier revision.** Use the [current P4 print and service guide](30-print.md) for springs, bearing retention, mounting and load estimates.

Use the revised assembly (archived domino-p4.FCStd) and [part mass table](../../mechanical/p4-mass.csv). The table covers three saved poses. Filter on one pose before summing. World units are millimetres, positive Z up and negative Y forward. Local offsets below are relative to the carrier pin centre in world axes.

## Mass inputs

The head includes the cabinet, cartridge, display, optical and audio parts, plate and rotating screws. The carried load adds the yaw motor, clamp, support, wrist hardware and bearings. Link masses are accounted separately. The two springs bridge fixed and moving bodies and are excluded from translated mass. Each has about 1.9 g of modeled wire. Base-mounted motors and horn screws are omitted from the gravity calculation.

Each part uses the volume-weighted centre of its CAD solids. This approximates the internal distribution of electronics, including the motor. Solid ASA equivalent at 1.07 g/cm³, aluminium at 2.70 and steel at 7.90 are design assumptions. Exact resin, porosity, shaft alloy, threaded holes and infill need confirmation. A slicer or measured parts should replace solid equivalents for production. The front surround changed from 103.24 to 58.95 cm³ with recessed pockets and sensor collars. The supplied display CAD occupies 87.09 cm³. A provisional 140 g assumes about 1.61 g/cm³ effective density across the modeled solids. [Waveshare](https://www.waveshare.com/5inch-hdmi-lcd-h-v4.htm) lists 271 g under package content. The heavier case puts all 271 g on the panel plus 25 g at (0,−25,80) for harness and unmodeled hardware. It is a sensitivity case, not a certified upper bound.

[XL330](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/) 18 g, [speakers](https://www.adafruit.com/product/3923) 3 g each, [amplifier](https://www.adafruit.com/product/6513) 3.5 g, [light](https://www.adafruit.com/product/5378) 1.9 g and [ToF](https://www.adafruit.com/product/5396) 1.8 g use vendor masses. Assume 4 g camera and 1 g per microphone. Use P4_DISPLAY_G and P4_HARNESS_G environment overrides for measured values. Set P4_BOM to an output CSV path and run FreeCADCmd on tools/p4-load.FCMacro from the project root. Require DONE. Retain the reference 140 g run for comparisons.

| Upright | Head g | Head CG | Carried g | Carried CG |
|---|---:|---|---:|---|
| Before, nominal | 568.88 | 0.07, −22.87, 95.52 | 645.63 | 0.05, −20.67, 85.81 |
| Revised, nominal | 521.49 | −0.35, −19.68, 95.38 | 598.24 | −0.31, −17.72, 84.92 |
| Revised, heavy | 652.49 | −0.19, −25.61, 95.69 | 754.24 | −0.17, −23.43, 86.84 |

## Mechanical advantage

Differentiate each fixed upper link constraint. For each side the projection of wrist velocity along the upper link equals the projection of crank tip velocity. Solve the two equations for vertical motion per input radian with the other input held. Virtual work gives the same coefficient in N mm per N of vertical payload. Add link self-weight by differentiating endpoint heights. Parallel orientation support transmits the eccentric pitch moment. The offset does not add gravitational work to ideal level translation. A static pitch moment of 104 N mm nominal and 173 N mm heavy acts on the leveling linkage upright.

| Pose | Front / rear absolute mm per rad | Gravity N mm nominal | Assisted nominal | Assisted heavy |
|---|---|---|---|---|
| Upright | 21.85 / 21.85 | 135.68 / 137.09 | 45.64 / 47.04 | 79.06 / 80.47 |
| Sleep | 25.71 / 25.71 | 163.49 / 166.35 | −6.59 / −3.73 | 32.75 / 35.61 |
| Look | 29.53 / 22.06 | 186.35 / 136.69 | 20.96 / 60.08 | 66.14 / 93.82 |

Signs after assistance are relative to lifting on each side. Negative means the spring tends to open the folded mechanism. A powered hold or mechanical latch is needed for assured sleep retention. Do not rely on friction. The imposed provisional motor screen is 104 N mm, one fifth of 520 N mm stall at 5 V. This is not a supplier continuous rating. A 15% reduction from nominal rear spring assistance in the heavy look pose raises demand to 105.3 N mm. Do not approve sustained operation until measured.

## Strength screening

The installed custom coils use 1.18 mm wire, nominal 14.3 mm mean diameter, about 4.71 winding turns at 119°, 90 N mm target preload and approximately 88 N mm/rad. The rate estimate uses E d⁴ / (2π 10.8 D N) with E = 207 GPa. The winding diameter varies slightly with installed angle. The [torsion spring design reference](https://www.maruho-htj.co.jp/en/mnet/design/torsion/) discusses sensitivity to mounting and friction. Peak corrected wire bending is about 1126 MPa before local end bend effects. A spring maker must qualify wire, bends, preload, set and fatigue. This geometry describes installed positions and is not a winding drawing. Nominal free orientation must be established with the maker.

Heavy case, twice static gravity. The screening calculation sums absolute projected link forces, pitch-couple reactions and an allowance for moving link weight. It uses projected lever arms and circular section moduli including a 3 mm centre bore on 6 mm pins. For the transfer pin the assumed bending envelope is twice (8 × follower load + 4.75 × reference load + 8 × moving link weight), in N mm. These are separate simplified load cases, not a complete stress field.

| Location | Peak nominal stress MPa | Minimum proof stress for 2× reserve MPa |
|---|---:|---:|
| Base stub | 95.32 | 191 |
| Rear elbow shaft | 64.62 | 130 |
| Wrist shaft | 46.99 | 94 |
| Transfer, increased 3 to 5 mm | 52.73 | 106 |
| Datum, increased 3 to 4 mm | 43.26 | 87 |
| Upper link eye net section | 6.12 | 13 |
| Crank reference section | 3.74 | 8 |

Use certified stock exceeding these minimums plus suitable local allowances. Link body reduced to 10.5 × 7 mm between full eyes. Ideal pinned Euler buckling of the thinner 3 × 6.6 × 60 mm leveling bar is about 2768 N against a 128.47 N force screen. This excludes holes and imperfections. The 3 mm transfer screening result was about 244 MPa after bezel relief and before reinforcement. Increasing its diameter is the main strength correction.

## Release gates

Check spring leg seating and hand clearance, continuous travel, coil contact, out-of-plane bearing couples, screw load sharing, shaft shoulder and tapped stress concentrations, clamp deformation, printed head attachment, thermal holding, backlash, fatigue and shock on hardware. No dynamic qualification or simulation has been performed. The three CAD checks are discrete. Weigh the assembled head and locate its balance point about two perpendicular support axes before setting final preload.

## Installed inlet revision, upright only

Run `P4_HARNESS_G=25 freecadcmd tools/p4-load.FCMacro` from the project root.
The inlet revision reads the saved head board, magnetic dock pair, two screws,
dock and grip directly. Effective densities in g/cm³ are 2.0 for populated
board and magnetic assemblies, 7.9 for screws and 1.07 for printed dock
parts. These are estimates. The 25 g moving cable allowance acts at the
wrist plus (0, −25, 80) mm and contributes to moving mass and torque only.
The fixed power deck and inlet do not ride on the linkage.

| Display assumption | Head mass | Head CG in assembly XYZ (mm) | Total moving | Peak assisted static torque |
|---|---:|---|---:|---:|
| 140 g | 528.94 g | −0.88, −18.49, 195.09 | 701.96 g | 68.33 N mm |
| 271 g | 659.94 g | −0.61, −24.58, 195.45 | 832.96 g | 96.39 N mm |

The other saved poses retain earlier geometry. Their load results cannot qualify
the installed revision in lean or sleep. Check the assembled moving harness,
display mass and spring assistance before selecting preload. The 104 N mm
screen is an estimate and gives no thermal or dynamic qualification.
