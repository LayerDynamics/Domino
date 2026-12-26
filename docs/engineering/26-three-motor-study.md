# Domino | Three-motor neck trade study

Research proposal. The four-motor P3 documents remain the comparison geometry. No firmware, dynamic simulation or new hardware tests. The three-motor target leaves BODY-02 open.

## Recommended mechanical layout

Use two independent transmissions concentric at the base. A drives a cross tube joining both lower arms. B drives an inner shaft on independent bearings. A 1:1 open synchronous belt connects that shaft to a transverse elbow shaft keyed to both upper links. Journal the elbow in the lower arms. Provide two output bearings and axial capture. Keep the drive pulley tight to a bearing to minimize cantilever. Neither shaft may be fixed to the other. The existing solid shoulder axle, its inside pillars and the separate elbow stubs must change. One-sided belt torque requires a torsional stiffness check. A duplicated belt would require matched timing and tension.

Use C for yaw above a passively leveled carrier. Keep roll positively constrained for the first mechanical layout. For pitch leveling, carry a fixed body reference via a second equal-pulley belt to a freely rotating sleeve at the elbow, then via a third equal-pulley belt to a pitch hub fixed to the head carrier. This second path must be isolated from B. An alternative uses two parallelograms. A shaped cam can introduce a repeatable nod linked to reach, with no independent nod command. If pitch is the priority, orient C for pitch and forego independent yaw. None of these choices closes independent lateral lean, pitch, roll and yaw.

## Comparison of 16 approaches

| Method | Use on Domino | Primary concern |
|---|---|---|
| [Open timing belt](https://dspace.mit.edu/bitstream/handle/1721.1/118671/1057343368-MIT.pdf#page=60) | B to elbow, preferred | Elasticity, preload, pulley envelope |
| [Crank and parallelogram](https://patents.google.com/patent/US4466307A) | All-rigid remote drive | Check toggle near deep fold |
| [Five-bar parallel arm](https://pagesperso.ls2n.fr/~briot-s/PubliRevues/CEP_PagisBoutonBriotMartinet.pdf) | Two grounded motors position one wrist | Different body, singularities, extra leveling linkage |
| [Cable capstan](https://open.metu.edu.tr/handle/11511/34606) | Thin remote drive | Slip and preload |
| Antagonistic tendon pair | Two directions per drum | Tension and stretch through elbow |
| Spur gears and idler | Two meshes preserve rotation sign | Backlash, noise and shaft count |
| Coaxial torque tube | Carry independent angles on one centerline | Bearing stack and routing |
| [Differential](https://jkros.org/_common/do.php?a=current&aidx=50837&b=&bidx=4552) | Share effort across two motors | Cross coupling, no extra independent axis |
| [Screw and bell crank](https://www.thk.com/eu/en/products/ball_screw/) | Base linear drive | Stroke and varying lever arm |
| [Strain wave](https://global.harmonicdrive.net/technology) | Compact reduction | Cost and backdrive resistance |
| [Cam and spring](https://www.sciencedirect.com/science/article/pii/S0093641308001535) | Shape gravity compensation | Custom profile and follower forces |
| [Base spring balancer](https://www.sciencedirect.com/science/article/abs/pii/S0957415821001914) | Reduce sustained holding effort | Variable payload and cable routing |
| [Noncircular gear and spring](https://research.vinuni.edu.vn/research-output/nonlinear-gear-spring-design-for-gravity-balancing-of-robotic-manipulators-with-variable-payloads-methods-and-comparison/) | Tailor compensation by angle | Manufacturing and calibration |
| [Clutch-selected axes](https://www.cambridge.org/core/journals/robotica/article/abs/modelling-trajectory-optimisation-and-prototyping-of-sequentially-actuated-manipulators/C02A30077B85455CF609A1AEC3AA7826) | More settable joints sequentially | Brakes, selectors, interrupted motion |
| [Spherical parallel wrist](https://robot.fsg.ulaval.ca/en/mecanismes-paralleles/loeil-agile) | Three orientation axes | Consumes motor budget without reach |
| Coupled folding linkage | One input extends, leaving two for gaze | Sacrifices independent forward reach |

Sources illustrate the principles. Rankings and packaging proposals are engineering judgments for this design.

## Geometry and force checks

Rear is +Y, height is +Z. Lower and upper absolute angles are alpha and beta measured from +Y. Each link has pin spacing L = sqrt(36² + 36²) mm. Wrist position is Y = L(cos alpha + cos beta), Z = 28 + L(sin alpha + sin beta). On the moving lower link a same-size open belt gives beta − alpha = B − alpha plus the assembly indexing offset. Thus B sets beta independently. Reduction belongs before the shoulder pulleys if retaining this relationship.

| CAD reference | Lower angle | Upper angle | A and B gravity torque magnitudes for 450 g at wrist |
|---|---:|---:|---:|
| Upright | 45° | 135° | 0.159, 0.159 N m |
| Forward | 59.86° | 173.27° | 0.113, 0.223 N m |
| Sleep | 10.18° | 169.82° | 0.221, 0.221 N m |

These are calculated magnitudes mgL times absolute cosine of each angle. Torques have opposite signs here. The earlier 450 g study value is illustrative. No link masses, offset head, wiring, friction, acceleration or margin included. At 24 teeth × 2 mm pitch the pitch radius is 7.64 mm, so 0.223 N m requires about 29.2 N tension difference, excluding pretension. Check bearing radial load separately. A 2:1 upstream reduction at assumed 90% efficiency requires 0.124 N m at the input and doubles input speed. This trades speed for leverage. It is not an efficiency measurement.

[150-2GT-6 belt](https://th.misumi-ec.com/en/vona2/detail/221004924958/?HissuCode=150-2GT-6) with two [24-tooth 2GT pulley candidates](https://sg.misumi-ec.com/pdf/fa/2015/p1_1415_001.pdf) gives 51 mm nominal center distance. The 0.088 mm difference from P3 still requires a tension and assembly solution. The 15.28 mm pitch diameter is smaller than the 16 mm bearing OD. Place the pulley beside the bearing. Verify minimum tooth count, shaft attachment, tooth load, belt working tension, flange and cable clearance before committing.

For an ideal zero-free-length spring from a crank of radius r to a fixed point h above the axis, opposing moment is k r h cos(angle). Two base cranks can therefore each balance one absolute angle. For the point-load example r = 20 mm and h = 25 mm give full ideal balance at k = 0.450 N/mm per shaft. Ordinary extension springs have free length and initial tension. This is a design target only. Provide preload adjustment, a supported rest and protection against snap-up with the head removed.

The next physical design check is a section through the concentric shoulder, elbow shaft and independent leveling sleeve with real pulley widths, shaft retention and cable bend envelopes. Select ratios using measured assembled head mass, center of gravity, speed and available continuous torque.
