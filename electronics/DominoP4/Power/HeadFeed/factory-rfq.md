# Domino P4 • factory harness request for quotation

**Engineering samples only.** Please quote one first article and your minimum production lot separately. Include tooling, lead time, shipping origin, lot traceability, production screening cost, exceptions and the cost of aged qualification. Return a feasibility response before fabrication. No order or substitution is authorized.

Reference assembly SHA-256 `4d6c86fd559d9b0e16c9590bfdd5433c4f710b9b65c9227a631d1e78ccb6bfea`. All dimensions are mm. Use the supplied STEP files in their common assembly coordinates. They show the permitted nominal routing and simplified interface envelopes. Supply your own dimensioned drawing, worst-case STEP model, process limits, strip and cut schedule, insertion sequence, strain relief and service instructions.

## Deliver fully terminated low-voltage wiring

- One red and one black TE Raychem 55A0111-12-2 / 55A0111-12-0 trunk. MEAN WELL UHP-200-12 DC position 3 positive and position 2 negative. Leave positions 1 and 4 guarded and unused. Confirm actual M3.5 clamp geometry and approved termination, tooling and insulation with the supply manufacturer. Do not rely on the reference terminal block solid for engagement.
- Two separate insulated 12 AWG to three 16 AWG copper ultrasonic splices. Demonstrate coating compatibility, pull strength, microsections, encapsulation, abrasion protection and fault withstand. Inlet on the X face and outlets on the upper Z face. Specify a feasible internal weld shape and wire exit radii. Each overmold including insulation must fit 8 × 11.6 × 9.7. Nominal separation is 0.92 along Y. Sum of inward size errors, movement and placement errors must be below 0.92. Limit combined inward movement, placement and size allowance to 0.15 per body. Include positive retention.
- Three independent Littelfuse 0FHM0003ZXJH holders with 0297004.L 4 A MINI inserts as candidates. Preserve all protection and service disconnects. Return exact holder outline with cap and fuse, hot drop, local temperature/current derating, fault coordination and insertion/removal space. Fully insulate all gauge transitions. No field splicing, crimping or soldering.
- Use harness.csv for polarity, wire and terminal mapping. FT ends at Phoenix Contact 1715022 J501. FM and FH end at TE 282834-2 J702 and J801. Confirm accepted strand class, strip length and factory end preparation. Label both ends and distinguish the two orange positive leads at each holder. Mains wiring and internal PCBs are outside this quote.

## Fit and length controls

The reference files MainsMateDC and BranchTray are existing interfaces. BranchFuse and BranchHolder files describe the installed fuse and holder envelopes. Match the following paths to interfaces.csv. Centerline distances exclude hidden strip, insertion, capture and tolerance. Report cut lengths separately.

| Circuit | Before fuse | After fuse | Return | Board tails + / − |
|---|---:|---:|---:|---|
| FT | 124.334 | 244.784 | 126.655 | InputLead1 / InputLead2 |
| FM | 120.300 | 63.699 | 169.018 | MotorInputSupply / MotorInputReturn |
| FH | 114.512 | 240.835 | 110.564 | HeadFeedInputSupply / HeadFeedInputReturn |

Use positive 73 ±1 and return 88 ±1, allowing 0.25 route growth per leg while retaining more than 18 beyond each 52.6052 and 68.5341 route for engagement, capture, tolerances and positive slack. Maximum trunk jacket 2.70. Minimum modeled centerline radius 15.247. Confirm the 3 straight at the supply and 4 at each weld are sufficient. The six holder leads use 2.40 diameter reference routing. State guaranteed maximum jacket OD. Report every departure for fit review. The longest lead leaves 12.32 before extra allowances if the factory partial strip is discarded at worst tolerance. Verify terminated installation through all passages and preserve tool access.

## Electrical acceptance

1. Common supply and return up to the split at 12 A combined must total ≤2.30 mΩ hot and aged including uncertainty. Copper ≤1.40 combined, each supply contact ≤0.35 and each weld ≤0.10. Include the actual mated contacts. No parallel paths. Quote screened lots ≤1.94 Ω/kft at 20 °C including uncertainty for the high-temperature comparison. Report actual resistance and temperature coefficient.
2. **FH is an end-to-end system target.** From the split through fuse, holder, wiring, terminations, traces and downstream wiring to both audio and panel loads and back, ≤80 mΩ new hot and ≤180 mΩ aged hot, preserving the 100 mΩ aging allocation. Exclude only the separately budgeted 53.4 mΩ switches and the common trunk. Quote guaranteed maximum values separately for the supplied lower loop to J801 including both connections and for any separately offered downstream leads. We must add the remaining installed losses before acceptance. A standalone 180 mΩ lower loop is unacceptable.
3. Keep the two J801 static runs at 222.385 positive and 249.081 return nominal centerline before terminations. Retain 0.75 mm² stranded ends. Include 80 mm extra stock per loop. Supply measured upper bounds ≤24 mΩ/m hot on the mixed feed and ≤30.5 mΩ/m downstream. At these wire allocations the worst path consumes 45.941 mΩ new hot, leaving 34.059 mΩ for **all** fixed elements including the fuse. Supply load-dependent data at steady load and startup, including approximately 3.20 A on FH. Identify any shortfall. Do not change fuse ratings.
4. Supply isolated four-wire results for every polarity/outlet combination using trunk-template.csv. Report upper uncertainty for each row covering all readings, calibration, aging protocol, production spread, temperature stabilization and current reversal. Use the actual unit identifier. Report new and aged data separately. Include 85–86 °C aged data and a separate 105–106 °C comparison only on an appropriately rated isolated article. Declare material limits before testing. Include FH segment readings and full-loop readings separately. No powered mains testing is requested.

## Fixed-loss build trial, both J206 and J51

Quote the existing 0297004.L 4 A MINI and 0FHM0003ZXJH unchanged.
Screen the installed fuse blade to blade at ≤32 mΩ and both holder interfaces
together at ≤9 mΩ, excluding wire. Repeat on replacement and after service.
Use the [Startup51 copper requirements](../Startup51/head-copper.json).
Allow ≤9 mΩ for Startup51 passive PCB losses including return and ≤7.8 mΩ
combined for all remaining terminations, splices, clamps and passive copper.
Measure each group separately at hot operating load with upper uncertainty.
Also measure the conductors independently at ≤46.2 mΩ and verify the specified
individual hot rates. Require the independent complete passive loop ≤104 mΩ
new hot and ≤204 mΩ after cycling. Keep switches separate at ≤53.4 mΩ.
The 80/180 mΩ sourcing goal remains a separate, stricter request.

Reject lots failing any limit. Retain fuse time-current, interruption and
thermal tests, replacement cycles, low-resistance prospective fault and
coordination testing. Report actual uncertainty, temperatures and serials.
No vendor capability or hardware qualification is assumed.
