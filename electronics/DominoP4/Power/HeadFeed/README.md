# Three protected DC branches

**Unpowered engineering revision.** Use the Field sheet of [DominoP4](../../DominoP4.kicad_sch), [branch schedule](harness.csv), [board links](../Power52.csv) and [head distribution](../Panel51/harness.csv). Repeated endpoint rows describe the same conductor.

The [lower rear grounded C14](https://www.schurter.com/en/datasheet/typ_6100-3.pdf) takes a North American 6009.1214 cord at 120 VAC, 60 Hz. See [source conductors](source.csv) and the [MEAN WELL UHP-200-12 drawing](https://www.meanwell.co.uk/assets/pdf/UHP-200-spec.pdf#page=5). Match the marked contacts. The [TE receptacle](https://www.te.com/en/product-520982-2.html) is a candidate pending insertion, retention and crimp qualification. The inlet has no fuse. AC protection, conductor ratings, clearance, strain relief, touch guards and fault coordination require review before energization. Never interrupt or fuse PE. Keep it separate from DC return and verify bond continuity to the supply frame and any conductive parts requiring protective bonding.

Use one 12 AWG trunk per polarity from the four-position DC output to two separate insulated 1-to-3 ultrasonic copper welds. The remaining output poles 1 and 4 stay unused and guarded. The shared 2.3 mΩ loop includes both terminations, both conductors and shared splice losses up to the split. At 12 A this permits 27.6 mV drop and 0.3312 W total shared loss. Measure hot and aged. Verify fault withstand on the unfused sections. J417–J419 identify the three pairs of splice outlets on the Field sheet. The three return legs meet at Split.RET. HF01_12V remains a local PCB net downstream of FH and Startup51.

| Pair in Field | CAD output Y in mm, positive / return | Positive protection | Destination positive / return |
|---|---|---|---|
| J417 | −14.02 / −25.90 | F401 FT | J422 → Power J501.1 / .2 |
| J418 | −6.10 / −17.98 | F402 FM | J420 → Motor51 J702.2 / .1 |
| J419 | −10.06 / −21.94 | F403 FH | J421 → Startup51 J801.2 / .1 |

These coordinates assume the installed component-side orientation. Verify insulation, polarity and continuity at each splice outlet. J502 supplies J803 on the control path only. J804 goes to the regulator through the J423 representation. The independent motor branch retains K701 and its secondary cutoff. Each branch uses a candidate 4 A MINI insert. The 5.22 A motor demand is downstream of conversion.

## Electrical limits

Run the simultaneous and fault cases with `python3 -B tools/p4-power54-rails.py --out "$OUTPUT_DIR"` from the project root using a private output directory. The 11.974575 V case includes 2.3 mΩ common impedance. Require 11.88–12.66 V at the loaded split. Reject the 11.70 V case. Measure the motor minimum against the 4.85 V floor at the current feedback setting. Factory tolerance, wiring and temperature can consume that margin.

For the installed design, screen at ≤104 mΩ new hot and ≤204 mΩ aged, excluding the 53.4 mΩ switch allowance. The stricter 80/180 mΩ sourcing requirement remains open. Preserve the original 120/220 stress cases. Include holder leads, both return and supply, and 80 mm additional stock. Use the [factory specification](factory-rfq.md) for lot selection and acceptance.

### Common harness construction

Use a factory-assembled insulated harness with the existing service disconnects. Specify TE Raychem [55A0111-12-2 red](https://www.te.com/en/product-2161263003.html) and [55A0111-12-0 black](https://www.te.com/en/product-2161163002.html). [Drawing 55A0111 rev R, table I](https://www.mouser.com/datasheet/2/418/tyco_electronics_tyels67564-1-1743854.pdf) lists a maximum diameter of 0.106 inch (2.6924 mm) and maximum 20 °C resistance of 2.02 Ω per 1000 ft. Confirm the current lot and drawing revision. The 2.70 mm CAD jacket is the rounded upper bound.

| Conductor | Maximum cut | Modeled centerline | Remaining for both terminations, tolerance and slack | Minimum modeled radius |
|---|---:|---:|---:|---:|
| Positive | 74 mm | 52.605 mm | 21.395 mm | 15.249 mm |
| Return | 89 mm | 68.534 mm | 20.466 mm | 15.247 mm |

Retain 3 mm straight at the supply and 4 mm at the splice in the model. These are design dimensions. Supplier bend approval, lug or clamp fit, engagement, strip lengths, strain relief and positive service slack remain unverified. The conductors touch nominal terminal faces. The unused length is not measured free slack.

Specify two independently insulated ultrasonic welds from one 12 AWG conductor to three 16 AWG conductors each. The [TS4 process range](https://www.telsonic.com/en/products/telsosplice-ts4/) covers the approximate 7.25 mm² bundle. Coating compatibility, tooling, microsections, pull tests and overmold dimensions still require a supplier sample. Each installed weld envelope is 8 × 11.6 × 9.7 mm. Specify [Littelfuse 0FHM0003ZXJH](https://www.littelfuse.com/assetdocs/littelfuse-fuse-holder-mini-fhm-datasheet.pdf?assetguid=339fa35e-eabc-45c5-9093-8abceaa8a2cf#page=2) for 16 AWG orange leads. The [holder drawing](https://www.littelfuse.com/assetdocs/0fhm0003zxja-2d-prints?assetguid=db134d92-ae4c-40d1-98fc-931a5b9a37c7) lists both leads at 276.8 ± 5 mm. The longest nominal positive path is 244.78 mm, leaving at least 27.02 mm before termination and trimming. Label FT, FM and FH at both ends. Retain each 4 A fuse. Verify usable lead length, GXL jacket against the 2.4 mm branch envelope, holder body, and board-end transitions before manufacture. FH still ends in 0.75 mm² and FT/FM in 18 AWG. Their transition joints remain inside branch resistance allocations and need physical validation.

The pair budget allows 1.40 mΩ copper, 0.35 mΩ per supply termination and 0.10 mΩ per weld including aging and measurement uncertainty. At an assumed 85 °C conductor temperature and a [0.004/°C correction](https://copper.org/publications/pub_list/pdf/A6163-ConnectabilityTesting.pdf#page=15), 163 mm of 12 AWG gives 1.3611 mΩ plus 0.90 mΩ at joint limits. At 105 °C that sum rises to 2.3475 mΩ and misses the new target. The former 140 mm 14 AWG design would reach 2.671 mΩ at 85 °C using the same wire family at catalog maxima. This comparison does not establish actual installed temperatures or joint resistances.

#### Hot conductor procurement screen

The reopened assembly has a 0.92 mm gap between the insulated splice bodies along Y. At fixed dimensions, opposed 0.46 mm shifts consume the entire gap. The combined inward growth, placement error and movement must stay below 0.92 mm to preserve separation. Axial capture must be below the full 8 mm body length to leave space for insulation. A smaller value still requires supplier confirmation of the actual weld and overmold.

Preserve both 18 mm routing allowances. At 105 °C and the catalog resistance ceiling the 1.40 mΩ copper allocation permits only 157.647 mm combined. The saved routes plus allowances require more than 157.639 mm with route growth, before cutting tolerances. Minimum production cuts total 159 mm. Trimming cannot guarantee compliance. A larger jacket would require new bend, clamp and clearance checks.

For a hot sample, request a four-wire lot screen on the same 12 AWG stock before cutting. At 163 mm total and 106 °C, the calculated ceiling at 20 °C is 1.947853 Ω/kft including uncertainty under the linear correction above. A procurement target of **≤1.94 Ω/kft including uncertainty** rounds down from that ceiling. This is a proposed selection within the existing wire family. Supplier yield, price, availability and the temperature coefficient on the delivered lot remain unknown. Keep the contact, weld and total limits unchanged. Screen the assembled sample directly as well. Do not infer clearance to operate at 105 °C from a wire calculation.

For an independently temperature-rated, isolated test article, add `--hot-trace FILE` to the ordinary `--trace FILE` command. Use the same schema and the same aged unit and dimensions for both runs. The additional file covers 105–106 °C. The base 85–86 °C run remains required. For each polarity, the three intervals for direct leg resistance minus weld resistance must share a possible value with the sum of the common wire and terminal intervals. A lower-temperature pass alone leaves high-temperature performance open.

Run `python3 -B electronics/DominoP4/Power/HeadFeed/qualify_trunk.py --self-test` for the analytical checks. Use `--trace FILE` for six independently measured aged leg readings on an isolated harness. The CSV header is

```csv
assembly_sha256,unit,aged,leg,outlet,cut_mm,insert_mm,capture_mm,slack_mm,temp_c,wire_mohm,terminal_mohm,weld_mohm,leg_mohm,uncertainty_mohm
```

Use aged=1 only after documented aging. Measure each Positive and Return leg to each FT, FM and FH outlet with four-wire instrumentation in a controlled 85–86 °C screening band. Include temperature drift in uncertainty. Use identical shared dimensions, and require overlapping measurement intervals for the common conductor and terminal. Record a positive upper uncertainty per reading and direct total leg measurements separately from contact, wire and weld readings. Screen worst positive plus worst return. Accepting one trace does not prove process capability.

### Source and downstream limits

Design setpoint 12.31 V. Using [manufacturer limits](https://www.meanwell.co.uk/assets/pdf/UHP-200-spec.pdf#page=2), budget ±1% including setup, line and load, ±0.03%/°C across a 25 °C offset and half the 240 mV peak-to-peak ripple on either side. This symmetric sensitivity gives 11.974575–12.645425 V. The minimum loaded split is 11.946975 V at 12 A. Verify actual peaks, load steps, temperature and measurement uncertainty against 11.88–12.66 V at the split. A setpoint alone cannot establish compliance.

At the legacy 33 nF 35.1721 W ramp demand the 3.225 A sensitivity limit requires 11.7877 V with the original 220 mΩ aged path plus 53.4 mΩ switches. The 11.88 V split requirement includes additional reserve. Retain 10.8 V at the remote load, 4.85 V at the motors and the original fuse, eFuse and cutoff settings. Run Panel51/check.py with `--j3 11.974575 12.645425 2.3 12` for the design case and substitute measured extrema and maximum hot loop resistance for qualification.

## Open qualification

The CAD parts represent fit envelopes. Confirm the supply variant, trimmed output limits, low-line derating and enclosed cooling. Verify input protection, isolation, strain relief, earthing class, enclosure materials and touch protection through a qualified mains safety review. Confirm branch fuse time-current coordination, fault interruption, hot contact losses, startup, shutdown and remote voltages on hardware. No fabrication or energization approval.

### UHP-200-12 operating limits in the lower bay

The installed bay has no aluminum heat spreader. The [published curves](https://www.meanwell.co.uk/assets/pdf/UHP-200-spec.pdf#page=3) do not give a separate 120 VAC ambient rating for this installation. Retain the existing 80% design cap through 50 °C solely to reject overloads. Report actual 120 VAC data separately. Verify the case at the marked tc point against 90 °C, local air temperature, wiring and terminal temperatures in the closed robot under sustained load. Obtain qualified mains review before powered testing.

### Harness and transient acceptance

Run `python3 -B tools/p4-uhp-fault.py` to reproduce the 5.22 A motor load and independent DC load-step fixture. The fixture applies or removes 4.95 A over 10 µs at the split. It does not represent a fourth production branch. At the modeled input minimum, removing 4.85 A with the former 6 mΩ common pair exceeded the head current guard. The 2.5 mΩ comparison gives 7.17 mA of head reserve. The 2.3 mΩ design at the former 12.30 V gives 11.00 mA on the same release and remains conditional on measured resistance, transient response and eFuse tolerance. Neither the ideal voltage source nor a single current step represents the complete supply dynamics.

### Thermal evidence

`python3 -B tools/p4-uhp-thermal.py --self-test` checks the analysis only. The trace format is in the script header. Use `--trace FILE --uncertainty DEG_C` with a calibrated closed-case recording from the identified assembly. The project screening protocol requires 30 minutes at nominal full load, samples no more than 60 seconds apart, and local air and case temperature spans no larger than 1 °C over the last ten minutes. Extend the soak if temperatures are still rising. Record actual power separately from the 151.92 W arithmetic upper bound. The trace cannot qualify terminal temperatures, protective earth or mains isolation.

For the controlled 120 VAC test, record synchronized true RMS line voltage, frequency, real AC input watts at the PSU, DC output amps and volts, local air and marked case temperature. Use the columns below. Never substitute apparent power (VA) for real watts or fill in nominal values. Old traces without input power or frequency cannot establish this result.

```csv
assembly_sha256,unit,closed,horizontal,seconds,vac,hz,ac_w,amps,volts,air_c,tc_c
```

The project test band is 119.9–120.0 V at 59.9–60.1 Hz, retaining the existing upper bound. Require at least one recorded 120.0 V sample in the final continuous 11.99–12.00 A soak. These are controlled test conditions, not grid tolerances. Review meter resolution and calibration separately. Loss per sample equals real AC watts minus DC volts times amps. Report the highest simultaneous loss, lowest efficiency and the remaining °C after temperature uncertainty. An observed 147.6 W soak cannot establish performance at 151.92 W. Missing data leaves qualification open.


#### Split-load sensitivity

At the historical 12.30 V trim the maintained fault command compares both timestep limits with a 0.5% increase in modeled head demand. At the 220 mΩ aged FH allocation the 1 µs result changes from +10.996 to −6.264 mA. At 200 mΩ the same perturbation gives +11.046 mA but 1% gives −6.004 mA. These increments probe model uncertainty. Neither is a supplier tolerance. Retain the production allocation and protection settings pending actual aged path loss, demand, source waveform and eFuse threshold data.

The 180 mΩ comparison gives +44.316 mA nominal and +10.676 mA at 1% added demand (1 µs). Keeping 100 mΩ for aging requires a new hot path of at most 80 mΩ. At the previous 49.345 mΩ worst wire allocation that leaves only 30.655 mΩ for all fixed losses, compared with 70.655 mΩ in the reference budget. Measure those losses separately before considering a change. The comparison does not establish that the stocked fuse, holder and contacts can achieve it.

### Factory sourcing target

See the [factory quote specification](factory-rfq.md). The current 220 mΩ aged FH regression remains the comparison case. For new sourcing require 180 mΩ aged end-to-end and 80 mΩ new hot. Retain the full aging allocation. The lower assembly alone cannot qualify either complete path.

[Hadfield Manufacturing](https://www.madesmarter.uk/media/xmwp15wj/hallmark-engineering-group-may-2025.pdf#page=20) is the first prototype inquiry for ultrasonic welding and four-wire testing. [Superior Harness](https://www.superiorharness.com/) is the alternative for splicing and overmolding. No supplier guarantee or approved production drawing has been received. Use the [holder drawing](https://www.littelfuse.com/assetdocs/0fhm0003zxja-2d-prints?assetguid=db134d92-ae4c-40d1-98fc-931a5b9a37c7) and [297 series fuse table](https://www.littelfuse.com/assetdocs/littelfuse_datasheet_297_mini32v.pdf?assetguid=42c9dd21-a88e-4328-8e67-2f832444faf1) for component review. A typical cold fuse value cannot be substituted for an aged hot upper bound.

### Release and production checks

The proposed 12.31 V setpoint preserves the 12.66 V absolute screen and all protective components. The calculated upper reserve falls from 24.75 to 14.575 mV. Include uncertainty, ripple and overshoot in the measured extrema before adopting this trim. The original 220 mΩ path at 5.22 A motor load and a 4.95 A release gains 3.06 mA to 14.056 mA at both time steps. A 0.5% head demand increase still misses by 3.184 mA. The conditional 180 mΩ procurement case gives 47.256 mA and retains 13.656 mA at 1% additional demand. No physical adjustment or qualification is implied.

### Distribution revision 4d6c86fd

Rebuild on a private copy using tools/p4-distribution.py apply(doc). The weld bodies moved 1.90 mm toward the supply and 0.32 mm apart per side. Outlet coordinates and switch protection stay fixed. Specify positive 73 ±1 mm and return 88 ±1 mm. At the short limits and +0.25 mm route growth, the remaining stock is 19.145 and 18.216 mm respectively. Confirm strip, insertion, weld capture and free slack on samples.

With FreeCAD Python run `tools/p4-trunk-fit.py --cut-error 1 --inward 0.15 --route-growth 0.25`. Opposing shifts leave 0.62 mm nominal separation. These bounds screen the two splice solids and cut lengths only. Supplier strain relief and mechanical retention remain open.

The fixed J801 pair now totals 471.466 mm, down 11.542 mm. No moving cable was shortened. At unchanged conductor rates the worst modeled path falls from 218.145 to 217.845 mΩ. Geometry alone still misses the additional 0.5% demand test. Require hot lot measurements of ≤24 mΩ/m averaged over the mixed feed including the extra 80 mm and ≤30.5 mΩ/m downstream. Keep 0.75 mm² stranded terminal ends, 16 AWG fuse leads and the 2.4 mm routing envelope. The legacy control retains 68.8 mΩ fixed and 100 mΩ aging. The revised trial requires a measured 57.8 mΩ fixed maximum and the same aging allowance. Test both the old 215 mΩ and revised 204 mΩ ceilings at both timesteps with 5.22 A motor and the unchanged 4.95 A step. This is conditional on measured losses.

## VIN154 qualification

[UNO Q VIN measurement and overload controls](uno-vin.md). No VIN current trace is available. The 25 W dummy-load case is separate from the 4 A converter-output comparison. Existing supply qualification for that stress remains open. Keep the 61-pose sweep paused.
