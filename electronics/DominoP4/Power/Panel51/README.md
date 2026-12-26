# Panel51 · local protected LCD rail

**Routed PCB candidate. Keep unpowered pending qualification.** Run `python3 -B electronics/DominoP4/Power/Panel51/check.py` from the checkout with ngspice installed. The executable consumes the protection circuit, harness and FH load equation. Thermal validation, mating and installed power remain open.

## Board and installation datums

Use [Panel51.kicad_pcb](Panel51.kicad_pcb) in KiCad 10. The 30 × 24 mm two-layer board carries 16 electrical components and two unplated 2.2 mm holes for M2 retention. F51, D51, C51 and C53 are on the back. The input run uses 1 mm traces. The regulated outputs use 0.75 and 0.65 mm trunks with 0.30 mm necks at U52. Both copper pours return to J51.1. The via at U52.8 joins the two ground pours. Check both face clearances and access to the screws after assembly.

| Feature | Installation coordinates in mm |
|---|---|
| Export | KiCad STEP with `--user-origin 100x100mm`, translate by (−16, 2, 158.865) without rotation |
| Substrate | X −16 to 14, Y −22 to 2, Z 158.865 to 160.375 in this export. Component seating planes at 158.78 and 160.46 |
| H51, H52 | X −13.5, Y −0.5 and −19.5 |
| J51 | Approach from +Y. Return at (−6.5, 1.8, 163.51), positive at (−9.04, 1.8, 163.51) |
| J52 | Approach from +Z. Pin 1 LCD5 at (0, −13.46), center vacant at (0, −16), pin 3 return at (0, −18.54). Housing seat Z 163 |
| Vertical extremes | Back reservoir C51 down to Z 148.78. J51 reaches Z 170.46 without the driver |

Generate a fresh populated STEP for every integration. Recheck the actual exported planes when KiCad settings or the stack change. A plug or cable is a separate installed part. The J52 guide must physically prevent reverse insertion before use.

The F51 model uses the [Littelfuse 451/453 series drawing](https://www.alldatasheet.co.kr/html-pdf/790915/LITTELFUSE/0451001.NRL/2434/4/0451001.NRL.html) with a nominal 6.10 × 2.69 × 2.69 mm body and 1.45 mm end caps. U51 uses the [Pololu 5267 outline](https://a.pololu-files.com/picture/0J14003.600.jpg), [component view](https://a.pololu-files.com/picture/0J13997.600.jpg) and a 2.54 mm straight header spacer. Its component positions and heights are estimates within a nominal 3.2 mm populated carrier height. J51 uses the shared Startup51 nominal screw terminal. These are project models. Confirm actual supplier tolerances, header trim, support of the far end of the regulator and the mating kit on hardware. The generic KiCad package models for passive parts also require confirmation against purchased parts.

## Integration

Follow the [Startup51 terminal schedule](../Power52.csv). The four head connections are repeated in [harness.csv](harness.csv) for reference and are wired once.

| From | To | Function |
|---|---|---|
| FH.out | J801.2 | Fused positive |
| Split.RET_H | J801.1 | Head return |
| J802.2 | S51.common | Delayed positive after U801 and U803 |
| J802.1 | S52.common | Head return to the distribution junction |

U801 pin 6 is the intermediate rail feeding U803. A connection there bypasses the delayed switch. Never wire to an IC pin. Run `python3 -B tools/p4-power51.py` to check the external schedule against fresh KiCad netlists and test fault injections before assembly review.

Use harness.csv instead of the legacy head inlet rows for the keyed HeadA revision. S51/S52 are separate, retained three-way power distribution junctions in the head after FH, each with a dedicated conductor per port. Preserve the original fused 0.75 mm² pair to the head. Keep +12 V and return in separate marked junctions. Never stack wires in J206. J51 mirrors the J206 clamp polarity. The return shares the head reference, never AUDIO_RETURN. Assess open returns through DSI shields and signal grounds.

In circuit.csv pin labels on U51 refer to its printed legend. NC entries are individually unconnected. U52 uses the RPW pin numbers. F51 protects the converter branch, D51 blocks reversed input, C51 damps line ringing. Place C52 and C54 at U52 pins 5 and 6 close to pin 8. Connect both divider returns to the quiet ground at pin 8. Leave ITIMER open for minimum intentional blanking. U52 provides back-to-back switching, reverse-current blocking, adjustable overvoltage disconnect, current limit, latched thermal fault and startup slew control. R56 bleeds the unpowered regulator node.

Use only the supplied 110 mm MX1.25 to 2.54 mm lead. J52 takes the two outside positions with the center electrically unused. Require a captive polarizing guide before use. Verify the actual kit polarity and fit with no supply present. Remove JSPI1 power and leave carrier J13 untouched. The DSI cable stays separate. Disconnect panel power by the housing before releasing the ribbon. Reroute and verify positive slack, access and withdrawal at J52. Reject any legacy JSPI1 connection or second power source.

## Selection and limits

- [Waveshare](https://www.waveshare.com/wiki/5-DSI-TOUCH-A) specifies 4.75 to 5.30 V, 0.5 A typical and maximum TBD. The JSPI1 screen at 4.61 to 4.65 V misses this range. A [D24V22F5](https://www.pololu.com/product/2858) with ±4% leaves 50 mV at low tolerance before protection and cable loss. [Pololu 5267](https://www.pololu.com/product/5267) provides ±2%, soft start and thermal and short protection in 10.2 × 19.1 × 3.2 mm. It needs a separately assembled protection circuit. The populated assembly occupies 30 × 24 × 21.68 mm before insertion and service space. It includes fourteen electrical items plus two connectors. Verify stock, assembled price and hot derating before selection freeze.
- [TI TPS259470L](https://www.ti.com/lit/ds/symlink/tps25947.pdf) Tables 5-1 and electrical characteristics, equations 2, 4 and 5. Use total ±0.05% divider resistance limits including drift and ±100 nA leakage. Rising OVLO spans 5.103 to 5.291 V. Only 3 mV nominal high-corner headroom remains before nuisance cutoff and 9 mV before the panel ceiling at the opposite corner. This disconnect cannot guarantee protection against a fast 12 V buck failure. Prove dynamic cutoff with a dummy load first. UVLO gates startup only. Its falling threshold cannot enforce the 4.75 V operating floor.
- R55 ±1% sets about 1.249 A nominal. Use 47 nF C0G ±5% at C53, KEMET C1206C473J5GACTU (1206, 50 V). For 470 µF plus C54 with 20% allowance, 3.82 µA and 1 A load, demand falls from 1.227 A with 10 nF through 1.069 A with 33 nF to 1.0484 A with 47 nF against a 1.113 A minimum. The 2200 µF control still exceeds the limit. U51 capacity, tolerances, soft start, OVLO recovery bypass of controlled slew and unmeasured LCD inrush all constrain actual startup.
- The loaded model budgets 45 mΩ for U52 and 75 mΩ for both leads, contacts and copper combined. The latter is a requirement to measure hot. At 1 A the model leaves 30 mV above minimum. The 120 mΩ fault control fails. At 80% assumed efficiency, 0.7 V combined branch drop and 10 mA control allowance, reserve 7.2 W incremental worst case. The 47 µF input plus unknown carrier capacitance charges before U52 acts.
- With 5.3 V forced on the output and U51 off, assumed 20 µA reverse injection gives RAW5 0.0765 V. Open R56, bypassed U52 and 100 µA each exceed a provisional 0.3 V screening limit. Measure actual reverse leakage and alternate supply paths. The model does not simulate reverse switching dynamics.

Before power-up, verify F51 interruption rating and time-current coordination with FH and source foldback, conductor heating, connector keying, flashover protection and continuity. Then qualify on an isolated current-limited fixture with dummy loads, including startup, short, open return, backdrive, buck failure, hot plug, thermal soak and power-order reversal. Scope both panel pins and the 12 V input. Confirm no data-pin injection with the host or panel off. Require measured peak current, operating rail inside the supplier range, no overshoot past 5.30 V and no unintended restart before mating the real panel.

## Protected 12 V input acceptance

The proposed UHP-200-12 feeds three independent protected branches. Check the loaded split and each endpoint. Physical qualification remains open.

At the historical 11.34 V stress point the two switches and a 120 mΩ loop already violate the ramp floor.

1. Require **11.88–12.66 V at the loaded DC split**, including ripple, simultaneous loading, line and temperature extremes, load steps and instrument error. Check each contact pair. The 11.88 V lower limit is an incoming screening requirement, not a guarantee from the part number. Reject a unit that misses it. Use the 12 A source screen with the three separately fused 4 A branches. The 7.5 A connector limit remains applicable to the legacy shared connector test only.
2. Include all three DCHead runs, the seated terminals and the moving loop. Allow 80 mm additional stock per round trip. See the [branch schedule](../HeadFeed/README.md).
3. Screen at ≤24 mΩ/m hot over the mixed feed and ≤30.5 mΩ/m downstream. Limit wire to 46.2 mΩ, new hot to 104 mΩ and aged to 204 mΩ with a separate 53.4 mΩ switch allowance. Retain stricter 80/180 mΩ factory targets and 120/220 mΩ comparison cases.
4. For each branch use four-wire measurements including both conductors and uncertainty, with simultaneous instrumented dummy loads. Run `python3 -B electronics/DominoP4/Power/Panel51/check.py --branch HeadAudio --screen MIN_V MAX_V LOOP_MOHM SWITCHES_MOHM PAIR_MM --fixed FUSE HOLDER BOARD OTHER --wire CONDUCTORS` for J206 and substitute `HeadPanel` for J51. All five component inputs are independent hot upper bounds in mΩ including uncertainty. See [fixed limits](../HeadFeed/factory-rfq.md). Replace both `--fixed` and `--wire` and their values with `--aged` on the same assembly after cycling. Retain both records. No physical measurements are on file.

The table below is the older 2 m stress comparison retained for regression. It cannot qualify a new harness. The aged aggregate ceiling still applies.

| Loop item | Allocation in mΩ | Evidence required |
|---|---:|---|
| Two output contacts | 60 | Measure the installed split pair including crimp transitions |
| FH | 40 | [0297004](https://www.littelfuse.com/assetdocs/littelfuse_datasheet_297_mini32v.pdf?assetguid=42c9dd21-a88e-4328-8e67-2f832444faf1#page=2) typical 121 mV at 4 A corresponds to 30.25 mΩ, with no hot maximum established here |
| Holder | 12 | Both clips and transitions |
| Clamps | 18 | All six series contact positions to the selected endpoint |
| Splices | 12 | Junctions and remaining joins |
| Copper traces | 14 | Hot board loss including returns |
| Conductors | 64 | Up to 2 m equivalent at 32 mΩ/m |

The simultaneous model includes 5.22 A motor load and a 220 mΩ aged head pair. See [the guarded source and sensitivity test](../HeadFeed/README.md).

## C53 startup and load release

U52 pin 7 controls LCD5 rise. Preserve R55, both input and local protection stages,
full 25 W compute and 1 A display loads. At 5.1 V the fast screening ramp increases
from 41.85 to 59.61 ms. Slow rise can take 310.72 ms. The estimates use the
[TI charging current corners and inrush equations](https://www.ti.com/lit/ds/symlink/tps25947.pdf)
as a linear slew approximation. At 1 A from the start and 565.2 µF, estimate U52
dissipation by integrating the switch drop over the ramp. This gives about
0.159 J fast or 0.800 J slow. The longer ramp increases thermal exposure.
Confirm U52 junction temperature, startup SOA, bias, actual LCD current,
reset timing, OV recovery, capacitor height and effective capacitance before release.

Run tools/p4-uhp-fault.py. Compare the held charging controls with the finite ramp,
a 10 ms delayed charging case and a separate settled release. Timing offsets are
stress stimuli. No timer or firmware delay is installed. The aggregate 148 µF
at Startup51 is a retained modeling envelope. The 1 µF local C805 and remote
reservoirs need bench correlation. No settled power reduction is assumed.
