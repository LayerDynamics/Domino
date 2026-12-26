"""Panel51 circuit and ngspice sensitivity screen. No board or scope access."""
import argparse
import csv
import json
import itertools
from pathlib import Path
import re
import subprocess
import math
import runpy
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent

def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

HEAD = (('Split.RET_H','J801.1'), ('FH.out','J801.2'),
        ('J802.1','S52.common'), ('J802.2','S51.common'))
# Procurement and four-wire acceptance limits. No measured unit is asserted.
SOURCE, UNSCREENED, FLOOR = 11.88, 11.34, 10.8
WIRE_MAX_MM, HOT_MOHM_M = 2000, 32
OHM_BUDGET = dict(mate=.060, fuse=.040, holder=.012, clamps=.018,
                  splices=.012, traces=.014, wire=WIRE_MAX_MM*HOT_MOHM_M/1e6)
WIRE_TARGET = sum(OHM_BUDGET.values())
AGING_OHM = .100  # Startup51 aged fault increment, whole path, not per contact
NEW_HOT_OHM = WIRE_TARGET - AGING_OHM
# Combined supply + return outside the saved paths. Retain both clamp entries,
# service allowance and fuse pigtails. Never shorten the moving neck loop.
EXTERNAL_MAX_MM = 80  # fuse leads now measured in CAD
FEED_HOT_MOHM_M = 26  # required hot average over mixed 16 AWG / 0.75 mm² feed
EQUIVALENT_MM = 1600
FIXED_HOT_OHM = NEW_HOT_OHM - EQUIVALENT_MM*HOT_MOHM_M/1e6
# Measured upper bounds required on production lots. Retain the older
# 26/32 model for independent stress cases, never infer lot data from AWG.
BUILD_FEED = 24.0
BUILD_DOWNSTREAM = 30.5
# Independent procurement caps in mOhm. No subtraction from the residual
# reference budget. The complete loop must also pass with uncertainty.
FIXED_CAPS = dict(fuse=32., holder=9., board=9., remaining=7.8)
BUILD_FIXED = sum(FIXED_CAPS.values()) / 1000
BUILD_NEW = .104
BUILD_AGED = BUILD_NEW + AGING_OHM
SWITCHES = .045 + .0084  # U801 and U803



def circuit(parts, links):
    nets = {}
    for part in parts:
        for pin in part['nodes'].split():
            contact, node = pin.split(':')
            key = part['ref']+'.'+contact
            require(key not in nets, 'duplicate pin')
            nets[key] = node
    expected = {
        'HF01_12V':'J51.2 F51.1 R57.1 TP51.1', 'FUSED':'F51.2 D51.A',
        'BUCK_IN':'D51.K C51.+ U51.VIN', 'RAW5':'U51.VOUT U52.5 C52.1 R51.1 R53.1 R56.1',
        'LCD5':'U52.6 C54.1 J52.1', 'UV':'U52.1 R51.2 R52.1',
        'OV':'U52.2 R53.2 R54.1','SLEW':'U52.7 C53.1','LIMIT':'U52.9 R55.1',
        'RETURN':'J51.1 U51.GND U52.8 C51.- C52.2 C54.2 R52.2 R54.2 R55.2 C53.2 J52.3 R56.2 R58.1 TP52.1',
        'PS_N':'J53.1 R58.2', 'PS_P':'J53.2 R57.2',
        'NC':'U51.EN U52.3 U52.4 U52.10 J52.2'}
    require(nets == {p:k for k,v in expected.items() for p in v.split()}, 'unsafe circuit')
    require(sorted((x['from'],x['to']) for x in links) == sorted([
        *HEAD,('S51.a','J206.2'),
        ('S52.a','J206.1'),('S51.b','J51.2'),('S52.b','J51.1'),
        ('J52.1','LCD.5V'),('J52.3','LCD.GND')]), 'unsafe harness')
    runs = HEAD + (('S51.a','J206.2'),('S52.a','J206.1'),
                   ('S51.b','J51.2'),('S52.b','J51.1'))
    colors = ('blue', 'orange', 'blue', 'orange', 'orange', 'blue', 'orange', 'blue')
    wires = {(row['from'],row['to']):row.get('wire') for row in links}
    for pair, color in zip(runs, colors):
        require(wires[pair] == 'FH 0.75mm2 '+color, 'wrong head pair gauge or polarity')
    vals = {i['ref']:i['part'] for i in parts}
    require(vals['R57']==vals['R58']=='100k 0.1%', 'panel sense protection')
    require(vals['U52']=='TPS259470LRPWR' and vals['U51']=='Pololu 5267'
            and vals['C53']=='47n C0G' and vals['R55']=='2670', 'wrong device or limit')
    return vals

def trip(rtop, rbot):
    # Total 500 ppm tolerance per leg including drift. Independent input leakage.
    corners = [ref*(1+rtop*a/(rbot*b))+leak*rtop*a
               for ref, a,b,leak in itertools.product(
               (1.183,1.223),(.9995,1.0005),(.9995,1.0005),(-1e-7,1e-7))]
    return min(corners), max(corners)

def endpoint(raw, amps, loop):
    # Enabled forward path only. Include eFuse and positive and return legs.
    deck = f"""Panel51 loaded DC
Vbuck raw 0 {raw}
Rswitch raw lcd 45m
Rpositive lcd plus {loop/2}
Rreturn minus 0 {loop/2}
Iload plus minus {amps}
.control
op
print v(plus,minus)
quit
.endc
.end
"""
    result = subprocess.run(['ngspice','-n','-b'],input=deck,text=True,check=True,
                            capture_output=True)
    require(not re.search(r'error|failed|fatal', result.stdout+result.stderr,re.I),result.stderr)
    got = float(re.search(r'v\(plus,minus\)\s*=\s*(\S+)',result.stdout).group(1))
    require(math.isclose(got,raw-amps*(loop+.045),abs_tol=2e-6),'solver disagreement')
    return got

def reverse(values, leakage, bypass=False, open_bleed=False):
    # Unpowered RAW5, LCD externally held at 5.3 V. Deliberately omit drain
    # through U51. Both eFuse resistor dividers are present. Leakage is a
    # sensitivity parameter for current reaching RAW5, not a silicon bound.
    uv = float(values['R51'])+float(values['R52'])
    ov = float(values['R53'])+float(values['R54'])
    resistance = .045 if bypass else 1e12
    deck = f"""Panel51 reverse static
Vforced lcd 0 5.3
Rbleed raw 0 {1e12 if open_bleed else float(values['R56'])}
Ruv raw 0 {uv}
Rov raw 0 {ov}
Rsw lcd raw {resistance}
Ileak lcd raw {leakage}
.control
op
print v(raw)
quit
.endc
.end
"""
    out = subprocess.run(['ngspice','-n','-b'],input=deck,text=True,check=True,
                         capture_output=True)
    require(not re.search(r'error|failed|fatal',out.stdout+out.stderr,re.I),out.stderr)
    return float(re.search(r'v\(raw\)\s*=\s*(\S+)',out.stdout).group(1))


# 12 AWG two-wire trunk, no parallel return. Maxima include aging.
TRUNK_MOHM = round(1.4 + 2*.35 + 2*.10, 3)  # copper, PSU contacts, ultrasonic joints
TRIM = 12.31  # design target only, require measured source envelope
SPAN = TRIM*(.01 + 25*.0003) + .240/2
UHP_LOW, UHP_HIGH = TRIM-SPAN, TRIM+SPAN


def check_j3_source(low, high, shared_mohm, peak_a):
    """Conservative upstream envelope including common return drop.

    Low/high include line, load, tolerance, temperature, ripple and transients.
    Do not count internal source loss twice in measured terminal voltage.
    The 2.3 mOhm shared allowance is additional to the independent FH pair.
    """
    require(UHP_LOW <= low <= high <= 12.66, 'upstream UHP source outside envelope')
    require(0 <= shared_mohm <= TRUNK_MOHM and 0 < peak_a <= 12, 'excess common loss or demand')
    split = low-shared_mohm*peak_a/1000
    require(split >= SOURCE, 'insufficient loaded UHP voltage at split')
    return split

# The production-source check above is necessary but insufficient for the
# separate 25 W dummy-load test with conversion losses after D2802.
STRESS_SOURCE_MIN = 12.35


def stress_source(low, high, shared_mohm, peak_a):
    split = check_j3_source(low, high, shared_mohm, peak_a)
    require(low >= STRESS_SOURCE_MIN, 'source cannot qualify the 25 W dummy-load case')
    return split


def loop_screen(hf):
    floor = check_j3_source(UHP_LOW,UHP_HIGH,TRUNK_MOHM,12.)
    print(f'UHP calculated {UHP_LOW:.5f}..{UHP_HIGH:.5f} V, split {floor:.5f} V, '
          f'low reserve {floor-SOURCE:.5f} V, high reserve {12.66-UHP_HIGH:.5f} V')
    for args in [(11.70,12.66,2.3,7.),(11.964,12.66,2.3,12.),(12.,12.67,0.,6.),
                 (12.18,12.66,2.31,6.),(12.04,12.66,2.3,12.01),
                 (12.08265,12.75735,2.3,12.),(UHP_LOW,UHP_HIGH,15.,12.)]:
        try:
            check_j3_source(*args)
        except ValueError:
            continue
        raise ValueError('missed UHP budget fault '+repr(args))
    # Constant power. Use the tighter of the voltage floor and U801 current limit.
    terminals = {r['Refs']:r['Value'] for r in rows(HERE.parent/'Startup51/Startup51.csv')}
    for ref, value in [('J801','282834-2'), ('J802','282834-2'),
                       ('U801','TPS259470LRPWR'), ('U803','TPS22811LRPWR')]:
        require(terminals[ref] == value, 'requalify loop for '+ref)
    ramp = 1 + 471e-6*1.2*3.82e-6/(47e-9*.95)
    ramp_w = FLOOR*(5.1*ramp/(.8*(FLOOR-.7))+.010)
    startup = runpy.run_path(str(HERE.parent/'Startup51/qualify.py'))
    limit = min(hf['FUSE_A'], 2970/(920*1.001), startup['bounds'](startup['ILM']['h'])[0])
    for name, extra in [('full',7.2), ('ramp',ramp_w)]:
        power = hf['HEAD_W'] + extra
        ceiling = (SOURCE-FLOOR)*FLOOR/power - SWITCHES
        minimum = max(FLOOR, power/limit)
        for supply in (UNSCREENED,11.5,11.7,11.85,SOURCE):
            available = (supply-minimum)*minimum/power-SWITCHES
            print(f'{name} inlet={supply:.2f} V electrical ceiling={available*1000:.2f} mOhm '
                  f'before aging reserve={(available-AGING_OHM)*1000:.2f} mOhm')
        source_min = minimum + power*(WIRE_TARGET+SWITCHES)/minimum
        require(source_min < SOURCE, 'inadequate source guarantee')
        current, receiving = hf['load'](SOURCE,power,WIRE_TARGET+SWITCHES)
        require(current < limit and receiving >= FLOOR, 'overload or undervoltage')
        def volts(pair, source=SOURCE):
            return hf['load'](source,power,pair+SWITCHES)[1]
        require(volts(ceiling-.001) > FLOOR > volts(ceiling+.001),
                'resistance boundary not detected')
        require(volts(.120,UNSCREENED) < FLOOR and volts(WIRE_TARGET,UNSCREENED) < FLOOR
                and volts(WIRE_TARGET,source_min-.010) < minimum,
                'head loop sensitivity changed')
        print(f'{name} {power:.4f} W, minimum source {source_min:.4f} V, '
              f'{SOURCE:.2f} V with {WIRE_TARGET*1000:.1f} mOhm gives {receiving:.4f} V '
              f'at {current:.4f} A, max {limit:.4f} A. '
              f'Unscreened 120 mOhm FAIL {volts(.120,UNSCREENED):.4f} V, '
              f'unscreened design FAIL {volts(WIRE_TARGET,UNSCREENED):.4f} V')

    for branch, (feed, neck, tail) in installed_head_mm().items():
        mm = feed + neck + tail
        print(f'{branch} round trip CAD {mm:.2f} mm, '
              f'with external allowance {mm+EXTERNAL_MAX_MM:.2f} mm')
    print('OPEN measure complete cut lengths and hot resistance including external leads')


def installed_head_mm(model=None):
    model = model or HERE.parents[3]/'mechanical/domino-p4-electronics.FCStd'
    with zipfile.ZipFile(model) as archive:
        doc = ET.fromstring(archive.read('Document.xml'))
    def pair(prefix,suffix=''):
        mm = 0.
        for polarity in ('Supply','Return'):
            name = prefix+polarity+suffix
            xml = doc.find(f'./ObjectData/Object[@name="{name}"]/Properties/'
                           'Property[@name="RouteLength"]/Float')
            require(xml is not None, 'missing feed path '+name)
            length = float(xml.attrib['value'])
            require(math.isfinite(length) and length>0, 'invalid feed length')
            mm += length
        return mm
    neck = sum(pair('Head12',suffix) for suffix in ('Base','','Tail'))
    additions = {f'Head{run}{leg}' for run in ('FeedInput','Panel','Audio')
                 for leg in ('Supply','Return')}
    present = additions & {o.get('name') for o in doc.findall('./ObjectData/Object')}
    require(present == additions, 'incomplete protected head route')
    # Per polarity, J801 has 3.7 mm straight and J802 a 0.05 mm
    # tangent plus a quarter turn. Include both 2.90 mm clamp probes.
    feed = pair('HeadFeedInput') + 2*(3.7 + 2.90)
    for name in ('DCHeadFeed','DCHeadFused','DCHeadReturn'):
        prop = doc.find(f'./ObjectData/Object[@name="{name}"]/Properties/Property[@name="RouteLength"]/Float')
        require(prop is not None and 0 < float(prop.get('value')) < 1000, 'missing or invalid '+name)
        feed += float(prop.get('value'))
    neck += 2*(.05 + math.pi*9.05/2 + 2.90)
    paths = {branch: (feed, neck, pair(branch)) for branch in ('HeadAudio','HeadPanel')}
    require(all((x[0]+EXTERNAL_MAX_MM)*FEED_HOT_MOHM_M + sum(x[1:])*HOT_MOHM_M <= EQUIVALENT_MM*HOT_MOHM_M for x in paths.values()), 'protected loop exceeds wire allocation')
    return paths


def installed_head_ohms(model=None):
    return {key: ((feed+EXTERNAL_MAX_MM)*FEED_HOT_MOHM_M/1e6,
                  neck*HOT_MOHM_M/1e6, tail*HOT_MOHM_M/1e6)
            for key,(feed,neck,tail) in installed_head_mm(model).items()}


def copper_screen():
    """First-order escape + barrel estimate, excluding planes and pad spreading."""
    root = HERE.parent/'Startup51'
    board = (root/'Startup51.kicad_pcb').read_text()
    fab = json.loads((root/'head-copper.json').read_text())
    require(fab['board_mm']==1.6 and '(thickness 1.6)' in board and
            1.6 <= fab['max_barrel_length_mm'] <= 1.70 and
            fab['min_outer_finished_um'] >= 70 and fab['min_barrel_wall_um'] >= 35 and
            .27 <= fab['min_finished_hole_mm'] <= .30 and
            .27 <= fab['min_escape_finished_mm'] <= .30, 'Startup51 copper requirement')
    # Read the two parallel arms of each of four eFuse power escapes.
    segments, vias = set(), set()
    for block in re.findall(r'\((?:segment|via)\s.*?\n\t\)',board,re.S):
        net = re.search(r'\(net "/H_(VIN|MID|OUT)"\)',block)
        if not net:
            continue
        def xy(tag):
            return tuple(map(float,re.search(r'\('+tag+r' ([^)]*)\)',block)[1].split()))
        if block.startswith('(via') and '(drill 0.3)' in block and '(layers "F.Cu" "B.Cu")' in block:
            vias.add((net[1],xy('at')))
        if '(width 0.3)' in block and '(layer "F.Cu")' in block:
            segments.add((net[1],frozenset([xy('start'),xy('end')])))
    length = 0.
    for net,x,offset in [('VIN',111.75,-.25),('MID',112.25,.25),
                         ('MID',119.75,-.25),('OUT',120.25,.25)]:
        for sign in (-1,1):
            a,b,c = (x,106.),(x,106+sign*1.6),(x+offset,106+sign*1.85)
            require((net,c) in vias and all((net,frozenset(edge)) in segments
                    for edge in [(a,b),(b,c)]), 'Startup51 escape geometry')
            length += (math.dist(a,b)+math.dist(b,c))/4  # two equal arms in parallel
    def estimate(foil,wall,width,hole,depth):
        rho = .01724*(1+.00393*(85-20))  # mOhm mm, assumed copper
        return rho*(length/(width*foil/1000)+2*depth/(math.pi*hole*wall/1000))
    reference = estimate(35,20,.30,.30,1.6)
    revised = estimate(fab['min_outer_finished_um'],fab['min_barrel_wall_um'],
                       fab['min_escape_finished_mm'],fab['min_finished_hole_mm'],
                       fab['max_barrel_length_mm'])
    require(revised < FIXED_CAPS['board'] and revised < reference, 'escape budget')
    print('Startup51 escapes only 85 C mOhm, hypothetical reference and proposed limits',reference,revised)
    return reference,revised


def screen_fixed(values, wire):
    require(0 < wire <= 46.2, "independent wire upper bound")
    # Hot upper bounds including uncertainty. No credit for spare capacity in another part.
    require(len(values)==4, 'four fixed component groups required')
    for (key,limit),value in zip(FIXED_CAPS.items(), values):
        require(0 < value <= limit, 'fixed loss outside allocation '+key)


def distribution_limits(model=None):
    paths = {}
    for key,(feed,neck,tail) in installed_head_mm(model).items():
        # Retain 80 mm slack, separately screened fixed losses and 100 mOhm aging.
        lengths = feed+EXTERNAL_MAX_MM, neck, tail
        resistances = tuple(mm*rate/1e6 for mm,rate in
                            zip(lengths,(BUILD_FEED,BUILD_DOWNSTREAM,BUILD_DOWNSTREAM)))
        require(sum(resistances)+BUILD_FIXED <= BUILD_NEW, 'distribution budget '+key)
        paths[key] = resistances
    return paths


def budget(values):
    for key, losses in distribution_limits().items():
        print(key, 'screened conductor budget mOhm', sum(losses)*1000,
              'aged mOhm', (sum(losses)+BUILD_FIXED+AGING_OHM)*1000)
    hf = runpy.run_path(str(HERE.parent/'HeadFeed/check_feed.py'))
    loop_screen(hf)
    # Worst 5.1 V output and 80% buck efficiency hypothesis. 0.7 V combined
    # SS34/branch input drop and 10 mA allowance for control current.
    for load in (.5,1.):
        allocation = 7.2*load
        # Same wire and two series switches as the protected source cases.
        power = hf['HEAD_W'] + allocation
        current,vin = hf['load'](SOURCE,power,WIRE_TARGET+SWITCHES)
        require(vin>=FLOOR,'head undervoltage')
        pin = vin*(5.1*load/(.8*(vin-.7))+.010)
        require(pin<allocation and current<hf['FUSE_A'],'FH budget exceeded')
        print(f'FH {current:.3f} A {vin:.3f} V, panel input {pin:.3f} W')
    # TI SLVSFC9C sections 6.5 and 7.3. Include +20% downstream capacitance.
    low_limit = 3334*.90/(float(values['R55'])*1.01)
    for nf,cap,expected in [(10,470,False),(33,100,True),(33,470,True),(33,2200,False),(47,470,True),(47,2200,False)]:
        rate = 3.82/(nf*.95)
        demand = 1+(cap+1)*1.2*.001*rate
        print(f'{nf} nF {cap} uF fast demand {demand:.4f} A, low limit {low_limit:.4f} A')
        require((demand < low_limit)==expected, 'inrush sensitivity lost')


def screen_source(low, high, wire_mohm, switches_mohm, length_mm, *, aged=False, branch=None):
    # One set per load path. Include the complete hot loop and meter uncertainty.
    require(SOURCE <= low <= high <= 12.66, 'loaded source outside qualified window')
    limit = BUILD_AGED if aged else BUILD_NEW
    require(0 < wire_mohm <= round(1000*limit,6), 'excess loop resistance for selected life stage')
    require(0 < switches_mohm <= round(1000*SWITCHES,6), 'excess combined switch drop')
    paths = installed_head_mm()
    # Without an endpoint, only accept a length that satisfies both paths.
    for key in ([branch] if branch else paths):
        cut = sum(paths[key])
        require(cut < length_mm <= cut+EXTERNAL_MAX_MM,
                'length inconsistent with '+key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stress25',action='store_true',help='Also require the 25 W dummy-load voltage window for --j3')
    parser.add_argument('--j3', nargs=4, type=float,
                        metavar=('UPSTREAM_LOW_V','UPSTREAM_HIGH_V','SHARED_MOHM','TOTAL_PEAK_A'),
                        help='Screen the upstream supply, shared loss and peak branch sum')
    parser.add_argument('--screen', nargs=5, type=float,
                        metavar=('MIN_V','MAX_V','LOOP_MOHM','SWITCHES_MOHM','PAIR_MM'),
                        help='Reject a measured supply or hot branch outside the allocation')
    parser.add_argument('--branch',choices=('HeadAudio','HeadPanel'))
    parser.add_argument('--aged', action='store_true', help='Check a post-cycle sample only')
    parser.add_argument('--fixed', type=float, nargs=4, metavar=('FUSE','HOLDER','BOARD','OTHER'),
                        help='New hot fixed losses in mOhm with uncertainty, required with new loop')
    parser.add_argument('--wire', type=float, help='Independent conductor upper bound in mOhm')
    args = parser.parse_args()
    if bool(args.fixed) != (args.wire is not None):
        parser.error('--fixed requires a separate --wire measurement and vice versa')
    copper_screen()
    if args.fixed:
        if not args.screen or args.aged:
            parser.error('--fixed requires a new hot --screen')
        screen_fixed(args.fixed,args.wire)
    elif args.screen and not args.aged:
        parser.error('new hot --screen requires --fixed FUSE HOLDER BOARD OTHER')
    if (args.aged or args.branch) and not args.screen:
        parser.error('--aged and --branch require --screen')
    if args.stress25 and not args.j3:
        parser.error('--stress25 requires --j3')
    if args.j3:
        print('UHP split lower bound V', check_j3_source(*args.j3))
        if args.stress25:
            print('25 W fixture voltage window only',stress_source(*args.j3))
        else:
            print('Basic split only. No 25 W stress qualification.')
    if args.screen:
        screen_source(*args.screen, aged=args.aged, branch=args.branch)
        print('Entered values meet the branch allocation only')
    screen_source(SOURCE,12.66,104,53.4,1690)
    screen_source(SOURCE,12.66,204,53.4,1690,aged=True)
    for aged,bad in [
        (False,(12.,12.66,115,53.4,1690)), (True,(12.,12.66,215,53.4,1690)),
        (False,(12.,12.66,120,53.4,1690)), (True,(12.,12.66,220,53.4,1690)),
        (False,(12.00,12.66,104.01,53.4,1690)), (False,(12.00,12.66,204,53.4,1690)),
        (False,(11.34,12.66,104,53.4,1690)), (True,(12.00,12.67,204,53.4,1690)),
        (True,(12.00,12.66,204.01,53.4,1690)), (True,(12.00,12.66,204,54,1690)),
        (True,(12.00,12.66,204,53.4,1738))]:
        try:
            screen_source(*bad,aged=aged)
        except ValueError:
            continue
        raise ValueError('missed out-of-spec source or harness')
    parts, links = rows(HERE/'circuit.csv'), rows(HERE/'harness.csv')
    values = circuit(parts, links)
    terminals = {pin for pair in HEAD for pin in pair}
    shared = [(r['from'],r['to']) for r in rows(HERE.parent/'Power52.csv')
              if terminals.intersection((r['from'],r['to']))]
    require(sorted(shared)==sorted(HEAD),'Power52 head terminal conflict')
    for index,row in enumerate(links):
        if row['to'].startswith('LCD.'):
            continue
        fault = links.copy()
        fault[index] = dict(row, wire='unspecified')
        try:
            circuit(parts, fault)
        except ValueError:
            continue
        raise ValueError('missed gauge change '+row['to'])
    for pin,old in [('J802.2','U801.6'),('J802.1','Split.RET_H'),('J802.2','J802.1')]:
        fault = [dict(r, **{'from':old}) if r['from']==pin else r for r in links]
        try:
            circuit(parts, fault)
        except ValueError:
            print('Rejected',old,'in place of',pin)
        else:
            raise ValueError('unsafe head terminal accepted')
    try:
        circuit(parts,links+[{'from':'FH.out','to':'S51.common'}])
    except ValueError:
        print('Rejected unprotected head splice')
    else:
        raise ValueError('missed U801 bypass')
    for ref,old,new in [('U52','6:LCD5','6:RAW5'),('J52','1:LCD5','1:RETURN'),
                        ('D51','A:FUSED','A:BUCK_IN'),('F51','1:HF01_12V','1:FUSED')]:
        fault = [dict(r,nodes=r['nodes'].replace(old,new)) if r['ref']==ref else r for r in parts]
        try:
            circuit(fault,links)
        except ValueError:
            continue
        raise ValueError('missed '+ref)
    try:
        circuit(parts,links+[{'from':'JSPI1.2','to':'LCD.5V'}])
    except ValueError:
        pass
    else:
        raise ValueError('missed second supply')
    uv,ov = [trip(float(values[a]),float(values[b])) for a,b in [('R51','R52'),('R53','R54')]]
    print('UV rising',uv,'OV rising',ov)
    require(uv[1]<4.9 and 5.1<ov[0]<ov[1]<5.30,'threshold window')
    for amps in (.5,.75,1.):
        low=endpoint(4.9,amps,.075)
        print('load A',amps,'low V',low)
        require(low>=4.75 and endpoint(5.1,amps,.075)<=5.3,'panel limits')
    require(endpoint(4.9,1,.12)<4.75 and endpoint(4.65,.5,.075)<4.75,'drop controls')
    budget(values)
    off = reverse(values,20e-6)
    fault = reverse(values,0,True)
    print(f'Reverse injection RAW5 {off:.4f} V at assumed 20 uA, {fault:.4f} V bypassed')
    require(off < .3 < fault and reverse(values,20e-6,open_bleed=True)>.3 and reverse(values,100e-6)>.3,'reverse sensitivity')
    print('PASS static circuit, wiring, eight gauge and eleven source controls, divider and enabled DC sensitivity.')
    print('OPEN panel peak, OVP delay, reverse leakage, fault interruption, thermal and installed tests.')

if __name__=='__main__':
    main()
