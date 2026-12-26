"""Aged supply loading plus separate 5V_SYS design limits. No motion or bench activity."""
import os
from pathlib import Path
import argparse
import csv
import itertools
import math
import runpy
import tempfile
import xml.etree.ElementTree as ET

import sexpdata
import shapely, scipy, numpy  # DC sheet model dependencies


ROOT = Path(__file__).resolve().parents[1]
HEAD = ROOT / 'electronics/DominoP4/Head/OptionA'
CT = HEAD / 'CT155/CT155.kicad_pcb'
MINIMUM = 21.3358


def copper(board, nets, minimum_width=0, divider_spurs=False):
    """Hot etched copper. Optionally separate the exact validated sense spurs."""
    def value(item, key):
        return next(x[1:] for x in item if isinstance(x, list) and str(x[0]) == key)

    lengths = {net: 0. for net in nets}
    reservoir = {}
    if divider_spurs:
        # Dedicated RAW5 branches to two decouplers on the input side of
        # U161. Count each for charging/discharging, never in series with
        # the steady load. Reject any changed layer, endpoints or width.
        for name, width, points in [
                ('C171', 1.1, [(-13.85,36),(-13.85,34.075)]),
                ('C172', 1., [(-13.275,30.75),(-14.75,32.225),(-14.75,34.075)])]:
            for pair in zip(points,points[1:]):
                reservoir[('F.Cu',frozenset(pair))] = name, width
    reservoir_squares = {}
    spurs = set()
    if divider_spurs:
        for face,points in [
                ('F.Cu',[(-14.75,34.075),(-21,34.075),(-23,36.075),(-23,37.5),
                          (-21.3,39.2),(-19.325,39.2),(-19.325,42)]),
                ('B.Cu',[(-24,33.075),(-24,34.075),(-21,34.075)])]:
            spurs.update((face,frozenset(edge)) for edge in zip(points,points[1:]))
    # New sense and bias branches are 0.20 mm. Identify each by endpoints
    # before separating from the 3 A trunk. A change of width or topology
    # requires another loss calculation. Coordinates in tenths of a mm.
    control = set()
    new_bias = set()
    if divider_spurs:
        for net,layer,points in (
            ('RAW5',0,[(-276.25,336),(-276.25,321),(-268,312.75),(-268,306.5)]),
            ('RAW5',1,[(-268,306.5),(-267,305.5),(-267,303)]),
            ('RAW5',0,[(-198,263),(-210,263),(-219,254)]),
            ('RAW5',0,[(-219,254),(-224,254),(-229,249)]),
            ('RAW5',1,[(-229,249),(-229,259),(-267,297),(-267,303),(-229,341),(-210,341)]),
            ('SYS5',0,[(-196,451),(-196,447),(-188,439),(-118,439),(-113.5,434.5)])):
            coords=[(x/10,round(y/10,4)) for x,y in points]
            control.update(('/'+net, ('F.Cu','B.Cu')[layer],frozenset(edge))
                           for edge in zip(coords,coords[1:]))
    # VIN monitor, latch and EN branches only. Bind both ends so a reroute
    # fails instead of dropping all narrow or newly added supply copper.
    if board == CT and '/VIN_SENSED' in nets:
        for layer,points in [
                ('F.Cu',[(-168,450),(-160,450),(-148,462),(-135,462),(-129,468)]),
                ('F.Cu',[(-168,450),(-181,450),(-193,462),(-228,462)]),
                ('B.Cu',[(-228,462),(-228,441),(-229,440)]),
                ('F.Cu',[(-229,440),(-208,440),(-199,431)]),
                ('B.Cu',[(-199,431),(-194,431),(-189,436)]),
                ('F.Cu',[(-158,244),(-162,240),(-178,240),(-172,246),(-167,243.8)]),
                ('B.Cu',[(-165,428),(-173,436),(-189,436),(-196,436),(-231,401),(-240,401)]),
                ('B.Cu',[(-240,401),(-266,401),(-275,392),(-275,294)]),
                ('B.Cu',[(-275,418),(-275,392)])]:
            coords=[(x/10,round(y/10,4)) for x,y in points]
            control.update(('/VIN_SENSED',layer,frozenset(edge))
                           for edge in zip(coords,coords[1:]))
        # Exact always-on reference, isolation bias and local return branches.
        for net,layer,points in [
                ('/VIN_RETURN', 'B.Cu', ((-9.84, -1.3), (-9.84, -0.35), (-10.55, -0.35), (-10.55, 2), (-4.125, 2), (-2, 4.125), (-2, 5))),
                ('/VIN_RETURN', 'B.Cu', ((-4.125, -0.3), (-4.125, 2))),
                ('/VIN_SENSED', 'B.Cu', ((-7.56, -2.25), (-5.675, -2.25))),
                ('/VIN_SENSED', 'B.Cu', ((-5.675, -2.25), (-5.675, -1.3), (-2.9, -1.3))),
                ('/VIN_SENSED', 'In1.Cu', ((-2.9, -1.3), (-4.5, 0.3), (-4.5, 12.75), (-3, 14.25))),
                ('/VIN_RETURN', 'B.Cu', ((-4.125, -2.25), (-2, -2.25), (-2, 5))),
                ('/VIN_SENSED', 'B.Cu', ((-7.85, 16.375), (-6.85, 16.35))),
                ('/VIN_SENSED', 'In2.Cu', ((-3, 14.25), (-5.9, 13.85), (-6.85, 15.2), (-6.85, 16.35), (-7.1, 22.3), (-9.3, 24.1), (-16.42, 24.1), (-16.7, 24.38), (-18, 23.08), (-21.8, 23.08), (-22.5, 22.8), (-26.5, 22.8), (-27.5, 23.8), (-27.5, 29.4))),
                ('/VIN_SENSED', 'B.Cu', ((-7.8, 21.4), (-7.1, 22.3), (-7.1, 23.3), (-9.2, 25.5))),
                ('/VIN_RETURN', 'B.Cu', ((-5.825, 14.8), (-4.8, 14.7))),
        ]:
            new_bias.update((net,layer,frozenset(edge)) for edge in zip(points,points[1:]))
        control.update(new_bias)
    squares = spur_sq = control_sq = 0.
    for seg in sexpdata.loads(board.read_text())[1:]:
        if not isinstance(seg, list) or str(seg[0]) != 'segment':
            continue
        net, width = value(seg, 'net')[0], value(seg, 'width')[0]
        if net not in lengths or width < minimum_width:
            continue
        length = math.dist(value(seg, 'start'), value(seg, 'end'))
        key = (value(seg,'layer')[0],frozenset(tuple(value(seg,q)) for q in ('start','end')))
        if (net,*key) in control:
            if width!=(.22 if (net,*key) in new_bias else .2):
                raise ValueError('control branch width changed')
            control.remove((net,*key))
            control_sq += length / width
            continue
        if net == '/RAW5' and key in reservoir:
            name, expected_width = reservoir.pop(key)
            if width != expected_width:
                raise ValueError(('reservoir neck width changed',name,width))
            reservoir_squares[name] = reservoir_squares.get(name,0.) + length/width
            continue
        if net == '/RAW5' and key in spurs:
            spurs.remove(key)
            spur_sq += length/width
            continue
        # C167 returns only its ITIMER current through this local pad stub.
        # It is not a series link in the 12 V supply or its main return.
        if (board == CT and net == '/VIN_RETURN' and width == .35 and
                key == ('F.Cu',frozenset(((-7.925,32.15),(-7.925,31))))):
            print('C167 timer return, mV at 2.5 uA',
                  2.5e-6*length/width*.01724*1.25545/(.060*.80))
            continue
        lengths[net] += length
        squares += length / width
    if reservoir:
        raise ValueError(('missing RAW5 reservoir copper',reservoir))
    for name, sq in reservoir_squares.items():
        print(name,'positive branch, hot mOhm',sq*.01724*1.25545/(.060*.80))
    if spurs or control:
        raise ValueError(('sense copper changed',spurs,control))
    if board == CT and '/VIN_SENSED' in nets:
        drop=.005*(control_sq*.01724*1.25545/(.060*.80)+1.25545)
        print('Latch bias branch loss mV at 5 mA',drop)
        if drop>1:
            raise ValueError('latch bias copper')
    if divider_spurs:
        # Worst-case shared sense loss includes 1 mA (two dividers)
        # across every control segment and 4 via allowances.
        sense_loss = .001*(control_sq*.01724*1.25545/(.060*.80)+4*1.25545)
        if sense_loss>.20:
            raise ValueError(('sense loss mV',sense_loss))
        print('Control divider loss upper screen mV',sense_loss)
        # Upper screen all three dividers together at 5.25 V across all spurs.
        i = sum(5.25/(r*.999) for r in [12430,39400,46500])+2e-7+20e-6
        drop = i*spur_sq*.01724*1.25545/(.060*.80)
        print('Divider spur loss mV',drop)
        if drop > .05:
            raise ValueError('recalculate divider loss allowance')
    if not all(lengths.values()):
        raise ValueError(('missing routed supply conductor', lengths))
    print(board.name, 'mm', lengths, 'nominal squares', squares)
    return .01724 * squares / (.060 * .80) * 1.25545


def live_inputs(out):
    check = runpy.run_path(str(ROOT/'tools/p4-power51.py'))
    check['schematic'](out)
    option = runpy.run_path(str(ROOT/'tools/p4-option-power.py'))
    fp = {c.get('ref'): c.findtext('footprint') for c in ET.parse(out/'Head.xml').findall('components/comp')}
    option['keyed_bom'](option['rows'](HEAD.parents[1]/'BOM.csv'),
                         option['rows'](HEAD/'HeadAKeyed.csv'), fp)
    pins, values = option['export'](out, 'sensor', CT.with_suffix('.kicad_sch'))
    with (HEAD/'CT155.csv').open(newline='') as src:
        documented = sorted((row['Reference'],row['Value'],row['Footprint'])
                            for row in csv.DictReader(src))
    actual = sorted((c.get('ref'),c.findtext('value'),c.findtext('footprint'))
                    for c in ET.parse(out/'sensor.xml').findall('components/comp'))
    if documented != actual:
        raise ValueError(('CT155.csv mismatch',set(actual)^set(documented)))
    with (HEAD.parents[1]/'BOM.csv').open(newline='') as src:
        parts = [row for row in csv.reader(src) if row]
    caps = [row for row in parts if row[0]=='C163 C164']
    resistor = [row[1:5] for row in parts if row[0]=='R166' and row[7]=='CT155']
    if resistor != [['1','Yageo','RT0603BRD071K24L','1K24 0.1%']]:
        raise ValueError(('unverified CT155 current limit resistor', resistor))
    if len(caps)!=1 or caps[0][1:5]!=['2','Murata','GRM32ER61C476KE15L','47u 16V X5R']:
        raise ValueError(('unverified RAW5 capacitance',caps))
    for ref,value in [('J157','ESQ-103-34-T-D'),('R160','10k 0.1%'),('R161','2k43 0.1%')]:
        if not any(r==ref and v==value for r,v,_ in actual):
            raise ValueError(('JSPI feedback model mismatch',ref,value))
    design_parts = {'J157':'ESQ-103-34-T-D',
                    'U168':'TLV9031DBVR','Q169':'DMN2056U-7','Q170':'2N7002,215',
                    'R181':'CRCW12063R90FKEAHP','R182':'RT0603BRD07523KL',
                    'R183':'PLTU0603U9761LST0','R184':'PLTU0603U9151LST0',
                    'C181':'GRM188R71H104KA93D','C171':'GRM32ER61C476KE15L','C172':'GRM32ER61C476KE15L',
                    'R179':'RT0603BRD07100RL','Q165':'MMBT3906LT1G','Q166':'2N7002,215','Q167':'2N7002,215',
                    'R175':'RT0603BRD0710KL','R176':'RT0603BRD0722KL',
                    'R177':'RT0603BRD0710KL','R178':'RT0603BRD0747KL',
                    'U167':'TPS70950DBVR','C178':'GRM188R71H104KA93D','C179':'GRM188R61A106KAALD',
                    'C180':'GRM188R71H104KA93D','Q168':'2N7002,215','R180':'RT0603BRD07100KL',
                    'U162':'TLV9031DBVR','U163':'OPA197IDBVR','U164':'LT6654AHS6-2.5#TRMPBF',
                    'U166':'TPS3808G25DBVR','C177':'GRM188R71H104KA93D',
                    'U165':'LT6654AHS6-2.5#TRMPBF',
                    'C173':'GRM188R71C105KA12D','C174':'GRM188R71H104KA93D',
                    'C175':'GRM188R71C105KA12D','C176':'GRM188R71H104KA93D',
                    'C167':'GRM1885C1H103JA01D','C170':'GRM188R71C473KA01D',
                    'R164':'RT0603BRD0736K5L','R167':'PLTU0603U9761LST0',
                    'R168':'PLTU0603U9001LST0','R169':'PLTU0603U9591LST0',
                    'R170':'PLTU0603U9001LST0','R171':'RT0603BRD071KL',
                    'R172':'RT0603BRD071ML','R173':'RT0603BRD0740K2L',
                    'C168':'GRM188R71H104KA93D',
                    'C169':'GRM188R71H104KA93D'}
    for ref,part in design_parts.items():
        if [r[3] for r in parts if r[0]==ref and r[7]=='CT155']!=[part]:
            raise ValueError(('CT155 protection BOM mismatch',ref,part))
    for key, bad in [('R182.2','VIN_RETURN'),('U168.5','SYS5'), ('Q171.5','VIN_SENSED'), ('Q172.3','RUN'),('Q169.1','TRIP5'),('Q170.3','UV'),('R181.2','RAW5'),('U168.4','REF25'),
                     ('U168.3','GUARD'),('C165.1','SLEW'), ('R179.1','SLEW_RC'), ('U160.2','VIN_SENSED'), ('U162.4','UV'), ('U162.5','RAW5'),
                     ('U166.6','RAW5'),('U167.5','VIN_SENSED'),('Q168.1','RUN'),('U166.5','REF25'), ('U166.1','RUN'), ('Q165.2','RAW5'), ('Q166.3','UV'), ('Q167.3','RUN'),
                     ('R177.2','KILL'), ('Q166.1','VIN_RETURN'), ('U162.4','RAW5'), ('U162.4','VIN_RETURN'), ('R169.1','SYS5'), ('U162.1','REF25'), ('U165.6','REF25'),
                     ('C171.1','SYS5'), ('C172.2','RAW5'), ('C167.1','VIN_RETURN'), ('U163.4','VSENSE'), ('R173.2','TRIM'), ('J157.2' ,'VIN_SENSED'), ('J157.6','ADC_GND'), ('U161.6','RAW5'),
                     ('U161.2','VIN_RETURN'), ('W155.2','VIN_FEED'), ('J157.4','SYS5')]:
        try:
            check['monitor']({**pins, key: bad}, values)
        except ValueError:
            continue
        raise ValueError(('accepted wiring fault',key,bad))
    print('CT155 pin, bypass and reverse feed substitutions rejected')


def source(out):
    thermal = runpy.run_path(str(ROOT/'tools/p4-head-thermal.py'))
    # HeadA monitor taps do not carry load current. Include all CT feed segments,
    # the new 3.6 mm return and both conductors of the stock extension.
    head = copper(HEAD/'HeadAKeyed.kicad_pcb', ['/VIN_RETURN','/HF01_12V'], 1.2)
    ct = copper(CT, ['/VIN_RETURN','/VIN_FEED','/VIN_SENSED','/VIN_BUCK'])
    wire = .01724 * (2*150/1.31 + 47.802388985/(math.pi*.25))
    # 1 mΩ plated-hole allowance, 4 x 3 mΩ aged XT contacts and 10 mΩ terminations.
    path = head + ct + 3.0 + (wire + 1)*1.25545 + 4*3 + 10
    print('Pre-converter loop mΩ including aged harness and 3 mΩ Q171 at 25 C only, hot margin open',path)
    # Preserve the legacy 25.15 W fixture including the original diode and
    # converter. The actual JSPI system draws through a separate buck.
    for name, resistance, load, cap, efficiency in [
            ('rejected', 99.159, 25.15, 13.32, .90),
            ('fixture', path, 25.15, 13.32, .90),
            ('system', path, 3*5.48+.150+12.66*.005, 24.62, .80)]:
        margins = []
        for voltage in [12.50,12.66]:
            for edge in [(4.95,0),(0,4.95)]:
                pair = []
                for step in (2,1):
                    _,issues,reserve = thermal['evaluate'](
                        out,f'{name}_{voltage}_{edge[0]}_',(cap,100,56.4,.01,True,efficiency),
                        step,source=voltage,compute_w=load,stimulus=edge,
                        vin_loop=resistance/1000,jspi=name=='system')
                    if issues or not math.isfinite(reserve):
                        raise ValueError((name,issues,reserve))
                    pair.append(reserve)
                if abs(pair[0]-pair[1])>.1:
                    raise ValueError(('step convergence mA',pair))
                margins.extend(pair)
        print(name,'minimum reserve mA',min(margins))
        if (min(margins) >= MINIMUM) != (name!='rejected'):
            raise ValueError(('reserve threshold mA',name,min(margins)))


def latch(out):
    """Exercise latch retention with Q168 drain released, RAW5 stuck and VIN cycled.

    This is a sensitivity screen for Q165/Q166/Q167, not a fitted supplier
    switching model. The supervisor stimulus starts at its output, so this
    test cannot qualify the upstream threshold or protect against fast edges.
    """
    import re
    import subprocess
    # onsemi MMBT3906LT1 table 2: gain floor 60 at 100 uA, 80 at 1 mA,
    # VCE,sat=0.25 V max at forced beta 10, 10 mA. Stress at forced beta
    # 10 for retention. Nexperia 2N7002 (Rev 7, table 7) supplies the
    # threshold range. Use a pessimistic 20 ohm switch and sweep assumed
    # lumped board/gate charge, without inferring a guaranteed delay.
    ib=(10.5-.95-.25)/(22e3*1.001)-.95/(10e3*.999)
    ic=12.66/(10e3*.999)
    sink=12.66*(1/22000+1/47000)/.999
    if ib*10 <= ic or sink>.003:
        raise ValueError(('Q165 drive, Q168 drain current',ib,ic,sink))
    print('Latch static screening uA, Q165 base/collector and Q168 drain',ib*1e6,ic*1e6,sink*1e6)
    rows=[]
    for v,beta,threshold,cgate,feedback in [
            (10.5,10,2.5,250,True), (12.66,100,1,50,True),
            (12.66,10,2.5,250,True), (12.66,100,1,50,False)]:
        wave=[]
        for step in (10,5):
            # The disconnected-drain control tests sensitivity to Q166.
            # Keep RAW5 independently high across trip to challenge Q167.
            path=out/f'latch-{v}-{beta}-{feedback}-{step}.cir'
            path.write_text(f"""CT155 upstream-powered latch with stuck RAW5
Vbus vin 0 PWL(0 0 250u {v} 900u {v} 920u 0 980u 0 1230u {v})
Vraw raw 0 PWL(0 0 350u 5.1 900u 5.1 920u 0 980u 0 1330u 5.1)
Vfault ov 0 PULSE(0 1 500u 5n 5n 10u 2m)
SoutB run 0 trip5 0 nfet
Bcmp push 0 V=5*v(ov)
Rpush push trip5 100
Cgs168 trip5 0 50p
R180 trip5 0 100k
R175 vin base 10k
R176 base run 22k
R177 kill 0 10k
R178 vin run 47k
R162 raw uv 29.4k
R163 uv 0 10k
Q165 kill base vin latchp
.model latchp PNP(Bf={beta} Is=1e-15 Cje=10p Cjc=5p Tf=1n)
S166 run 0 kill 0 {'nfet' if feedback else 'open'}
S167 uv 0 kill 0 nfet
.model nfet SW(Ron=20 Roff=50meg Vt={threshold} Vh=.05)
.model open SW(Ron=50meg Roff=50meg Vt={threshold} Vh=.05)
Cgate kill 0 {cgate}p
Crun run 0 50p
Cuv uv 0 50p
.tran {step}n 1450u 0 {step}n
.meas tran boot MIN v(run) from=350u to=490u
.meas tran initial MIN v(uv) from=400u to=490u
.meas tran trip WHEN v(uv)=.3 FALL=1
.meas tran retained MAX v(run) from=520u to=899u
.meas tran disabled MAX v(uv) from=520u to=899u
.meas tran restart MIN v(uv) from=1350u to=1440u
.end
""")
            result=subprocess.run(['ngspice','-b',str(path)],cwd=out,capture_output=True,text=True)
            text=result.stdout+result.stderr
            path.with_suffix('.log').write_text(text)
            result.check_returncode()
            vals={key:float(val) for key,val in re.findall(
                r'(?m)^(boot|initial|trip|retained|disabled|restart)\s*=\s*([-+.eE0-9]+)',text)}
            if len(vals)!=6 or 'aborted' in text.lower():
                raise ValueError(('latch waveform incomplete',path,vals))
            if min(vals['initial'],vals['restart'])<=1.223 or vals['boot']<=1.26:
                raise ValueError(('failed cold start or reset',path,vals))
            if feedback:
                if max(vals['retained'],vals['disabled'])>.3:
                    raise ValueError(('unlatched after pulse',path,vals))
            elif vals['retained']<=1.26 or vals['disabled']<=1.223:
                raise ValueError(('Q166 open should cause unsafe restart',path,vals))
            wave.append(vals)
        if abs(wave[0]['trip']-wave[1]['trip'])>20e-9:
            raise ValueError(('timestep sensitivity',wave))
        delay=(wave[1]['trip']-.0005)*1e6
        if not 0<delay<10:
            raise ValueError(('latch missed trip stimulus',delay))
        print('Q166 feedback',feedback,'VIN',v,'beta',beta,'Q168 drain to UV us',delay,wave[1])
        if feedback:
            rows.append(delay)
    return max(rows)


def shunt(guard, delay=.115, mode="active", early=False, boot=False):
    """U168 and Q169/Q170. Stress assumptions, no guaranteed slow-ramp delay."""
    if mode=="legacy":
        return "Vdumpoff dump 0 0\nVbleedoff bleed sys 0"
    ratio=9760*(.9993 if early else 1.0007)/(9000*(1.0007 if early else .9993))
    threshold="v(bakref)+.002" if boot else str(guard/(1+ratio))
    enable="v(safe5)>1.65"
    # Use a finite output stage with explicit gate capacitance. No sub-us
    # resolution is claimed for the long supervisor-startup screen.
    drive="Ed src 0 cmp 0 0.5" if boot else f"""Rd cmp tapd 1k
Td tapd 0 senseout 0 Z0=1k TD={delay}u
Rtd senseout 0 1k
Ed src 0 senseout 0 1"""
    return f"""R183 sys clampdet {9753.168 if early else 9766.832}
R184 clampdet 0 {9150*(1.0007 if early else .9993)}
B168 cmp 0 V=({enable} && v(clampdet)>{threshold})?2*v(safe5):({.35 if early else 0}*(v(safe5)>1.65))
{drive}
Rg src dump 100
Cgs dump 0 1500p
R182 dump clampdet {523000*(1.004 if early else .996)}
S170 run 0 dump 0 nfet
S169 bleed 0 dump 0 {'shuntfet' if mode=='active' else 'open'}
.model shuntfet SW(Ron=.100 Roff=1G Vt=2.5 Vh=.05)
R181 sys bleed 3.939
"""


def failed_high(folder, bulk, guard, backup, v0):
    """Challenge shutdown using detected output voltage and a fault current.

    Counterexample screen, not a fitted buck or comparator macromodel.
    Start charged. Use the same worst-gain latch model as the retention
    exercise. No injected supervisor pulse or forced regulator voltage.
    """
    import re
    import subprocess
    # Take the actual switch and transistor network from the retention
    # producer to avoid a second, divergent model of the same components.
    template=(folder/'latch-12.66-10-True-5.cir').read_text()
    network=template[template.index("SoutB "):template.index(".tran ")]
    observed=[]
    cases=[(scale,delay,.115,1.5,"active") for scale in (.5,1)
           for delay in (.115,.46,3,18)]
    cases += [(.5,18,t,1.5,"active") for t in (.46,1,3,18)]
    cases += [(.5,18,.115,1.5,m) for m in ("legacy","open")]
    for scale,delay,secondary,en,mode in cases:
        cap=bulk*scale
        samples=[]
        for dt in (5,2.5):
            path=folder/f'failed-high-{cap}-{delay}-{secondary}-{en}-{mode}-{dt}.cir'
            # A 1 A diagnostic fault held for 55 us. The modeled
            # RAW5 stays below VIN. Ideal comparator delay lines use *typical*
            # and delayed ramp screens. The EN delay is independently stressed.
            path.write_text(f"""J207 no-load failed-high challenge
Vbus vin 0 12.66
Vsafe safe5 0 5
Istep 0 raw PWL(0 0 5u 0 5.01u 1 60u 1)
Craw raw 0 {cap}u
C166 sys 0 1u
{'' if mode=='legacy' else 'C181 safe5 0 100n'}
Rload sys 0 1meg
Bdet d 0 V=(v(vg)>{guard/(1+9760*1.0007/(9000*.9993))})?2:0
Rout d dl 1k
Tguard dl 0 ov 0 Z0=1k TD={delay}u
Rt ov 0 1k
Bbackup d2 0 V=(v(raw)>{backup})?1:0
R2 d2 dl2 1k
Tbackup dl2 0 off 0 Z0=1k TD=1.2u
Rt2 off 0 1k
Bdrive cmd 0 V=(v(uv)>1.223 && v(off)<0.25)?2:0
Rcmd cmd dcmd 1k
Tcmd dcmd 0 arm 0 Z0=1k TD={en}u
Rarm arm 0 1k
Sgate raw sys arm 0 gate
.model gate SW(Ron=.045 Roff=1G Vt=.5 Vh=.05)
R167 sys vg 9766.832
R168 vg 0 8993.7
{shunt(guard,secondary,mode)}
{network}
.ic v(cmd)=2 v(dcmd)=1 v(arm)=1 v(raw)={v0} v(sys)={v0} v(run)=12.66 v(kill)=0 v(base)=12.66 v(uv)={v0*10/39.4}
.tran {dt}n 55u 0 {dt}n uic
.meas tran heat INTEG par('(v(sys)-v(bleed))^2/3.939') from=5u to=55u
.meas tran watts MAX par('(v(sys)-v(bleed))^2/3.939') from=5u to=55u
.meas tran high MAX v(sys) from=5u to=55u
.meas tran sensed WHEN v(sys)={guard} RISE=1
.meas tran cutoff WHEN v(arm)=.5 FALL=1
.meas tran retained MAX v(run) from=50u to=55u
.control
set numdgt=16
set wr_vecnames
set wr_singlescale
run
wrdata {path.name}.txt v(raw) v(sys) v(ov) v(uv) v(arm) v(run) v(dump) v(bleed)
.endc
.end
""")
            result=subprocess.run(['ngspice','-b',str(path)],cwd=folder,capture_output=True,text=True)
            text=result.stdout+result.stderr
            path.with_suffix('.log').write_text(text)
            result.check_returncode()
            vals={key:float(val) for key,val in re.findall(
                r'(?m)^(high|sensed|cutoff|retained|heat|watts)\s*=\s*([-+.eE0-9]+)',text)}
            if (len(vals)!=6 or 'aborted' in text.lower() or
                    not 5e-6<vals['sensed']<vals['cutoff']<55e-6 or vals['retained']>.3):
                raise ValueError(('failed-high response incomplete',path,vals))
            samples.append(vals)
        if abs(samples[0]['high']-samples[1]['high'])>.001:
            raise ValueError(('failed-high peak timestep sensitivity',samples))
        print('Failed-high 1 A, mode, U168 us, EN delay us',mode,secondary,en,'RAW5 uF',cap,'detector us',delay,'SYS5 peak V and event times s',samples[-1])
        if mode=='active':
            observed.append(samples[-1]['high'])
            if delay==18 and secondary<=.46 and not 0<vals["heat"]<.0005:
                raise ValueError(('shunt pulse absent or above 0.5 mJ challenge',vals))
        elif vals['high']<=5.25 or vals['watts']>.001:
            raise ValueError(('removed shunt negative control',mode,vals))
    if observed[0]<=observed[4] or observed[-1]<=5.25:
        raise ValueError(('reservoir or delayed detector negative control',observed))
    return max(observed)


def transient(folder, bulk, before, after, guard_min, dump_min):
    """Solve load and supply sequence sensitivity without inventing a buck transfer curve."""
    import subprocess, math
    def solve(name, circuit, vectors, duration):
        file=folder/(name+'.cir')
        file.write_text(circuit+f"""
.control
set numdgt=16
set wr_singlescale
set wr_vecnames
run
wrdata {name}.txt {vectors}
quit
.endc
.end
""")
        r=subprocess.run(['ngspice','-b',file.name],cwd=folder,capture_output=True,text=True)
        text=r.stdout+r.stderr
        file.with_suffix('.log').write_text(text)
        r.check_returncode()
        rows=[tuple(map(float,row.split())) for row in file.with_suffix('.txt').read_text().splitlines()[1:]]
        if ('aborted' in text.lower() or not rows or rows[-1][0]<duration*.99999 or
            any(a[0]>=b[0] for a,b in zip(rows,rows[1:])) or
            any(len(row)!=1+len(vectors.split()) or not all(map(math.isfinite,row)) for row in rows)):
            raise ValueError(('waveform incomplete',file))
        return rows

    failures=[]
    template=(folder/'latch-12.66-10-True-5.cir').read_text()
    network=template[template.index("SoutB "):template.index(".tran ")]
    # Same aggregate JSPI load (UNO Q including ASX00083), protection and
    # reservoir for each case. Native 2440 is a ratio study only. No claim
    # about the actual joint load profile or the converter transfer curve.
    for mode, bottom, sign in itertools.product(('servo','native'), (2430,2440), (-1,1)):
        if mode=='servo' and bottom!=2430:
            continue
        label=f'{mode}-{bottom}'
        prefix='load' if mode=='servo' else f'load-{label}'
        g=.001*sign
        fb=1+15*g
        base=fb*(1+10000*(1+g)/(bottom*(1-g)))+.551*g
        k=10000*(1+g)/(40200*(1-g))
        if mode=='native' and base>=min(guard_min,dump_min):
            # A protection trip before the pulse invalidates the already-on
            # initial state. Never force a 3 A sink through an open switch.
            print(label,'corner',sign,'REJECT unloaded command V',base,
                  'earliest shutdown V',min(guard_min,dump_min),'no load deck')
            failures.append(f'{label} corner={sign} pre-pulse guard conflict')
            continue
        # Algebraic divider target includes reference, resistor and bias corners.
        # The native case has no U163/U164, R169-R173 or C170 servo.
        control=f"""Vref ref 0 {2.5+7*g}
R169 raw sense {9590*(1+.7*g)}
R170 sense 0 {9000*(1-.7*g)}
R171 sum ref {1000*(1+g)}
R172 trim sum {1e6*(1-g)}
C170 trim sum 47n
Gamp 0 pole sense sum 1
Rpole pole 0 1meg
Cpole pole 0 15.91549n
Bamp trim 0 V=max(.1,min(4.5,v(pole)))
Breg target 0 V={base}+{k}*({fb}-v(trim))""" if mode=='servo' else f'Vreg target 0 {base}'
        monitor='trim' if mode=='servo' else 'target'
        # Ideal command, then finite current response with tau equal to one typical
        # switching period. Neither is a TPSM53604 device model. The finite case
        # has no output sink, up to 4 A sourcing and a real reservoir state.
        for finite in (False,True):
            converter=('Bconv 0 raw I=min(4,max(0,(v(target)-v(raw))*'+str(115.668)+'))'
                       if finite else 'Econv raw 0 target 0 1')
            minima=[]
            for dt in (20,5):
                rows=solve(f'{prefix}-{sign}-{int(finite)}-{dt}',f"""CT155 {label} 1 us / 200 us / 3 A JSPI
.options method=gear
{control}
{converter}
Craw raw 0 {bulk}u
Vbus vin 0 12.66
Vsafe safe5 0 5
R167 sys vg 9753.168
R168 vg 0 9006.3
{shunt(guard_min,early=True)}
Bdet d 0 V=(v(vg)>{guard_min/(1+9753.168/9006.3)})?2:0
Rout d dl 1k
Tguard dl 0 ov 0 Z0=1k TD=.115u
Rt ov 0 1k
Bdrive cmd 0 V=(v(uv)>1.223)?2:0
Rcmd cmd dcmd 1k
Tcmd dcmd 0 arm 0 Z0=1k TD=1.5u
Rarm arm 0 1k
Sgate raw sys arm 0 gate
.model gate SW(Ron={before} Roff=1G Vt=.5 Vh=.05)
{network}
* Start in the already-on state, then freely solve the bistable network.
.ic v(run)=12.65 v(kill)=0 v(base)=12.65
C166 sys 0 1u
C181 safe5 0 100n
Rpost sys jspi {after}
Vprobe jspi load 0
Iload load 0 PWL(0 0 10u 0 11u 3 211u 3 212u 0 350u 0)
.tran {dt}n 350u 0 {dt}n""",f'v(jspi) v(sys) v(raw) i(Vprobe) v({monitor}) v(arm) v(run)',350e-6)
                if rows[0][6]<.5 or rows[0][7]<10 or not 4.75<rows[0][1]<5.25:
                    raise ValueError('Loaded waveform did not start in the regulated state')
                if any(row[6]<.5 or row[7]<10 for row in rows):
                    failures.append(f'{label} Guard or UV latched during 3 A pulse')
                if not all(abs(row[4]-3)<1e-5 for row in rows if 11e-6<=row[0]<=211e-6):
                    raise ValueError('3 A pulse missing')
                minima.append(min(row[1] for row in rows))
                high=max(row[1] for row in rows)
                print(label,'JSPI sign, finite, step ns, min/max V',sign,finite,dt,minima[-1],high)
                print('SYS5 peak, minimum RUN and minimum arm V',max(row[2] for row in rows),
                      min(row[7] for row in rows),min(row[6] for row in rows))
                if max(row[2] for row in rows)>=min(guard_min,dump_min):
                    failures.append(f'{label} Load release reaches earliest SYS5 shutdown threshold')
                if minima[-1]<4.75 or high>5.25:
                    failures.append(f'{label} JSPI finite={finite} corner={sign} step/release')
            if abs(minima[1]-minima[0])>.001:
                raise ValueError(('load timestep sensitivity',minima))
    template=(folder/'latch-12.66-10-True-5.cir').read_text()
    network=template[template.index("SoutB "):template.index(".tran ")]
    for delay,enabled in ((.1,1),(10,1),(200,1),(10,0)):
        rows=solve(f'start-{delay}-{enabled}',f"""Comparator readiness vs startup, times in ms
Vbus vin 0 PWL(0 0 .25m 12.66)
Vref ref 0 PWL(0 0 {delay}m 0 {delay+.2}m 2.5)
Vraw raw 0 PWL(0 0 .25m 0 4.25m 5.175)
Vbakref bakref 0 PWL(0 0 {delay}m 0 {delay+.2}m 2.5)
Vsafe safe5 0 PWL(0 0 .25m 0 1m 5)
Bvalid valid 0 V=(v(ref)>2.33 && v(safe5)>1.8)?2:0
Rvalid valid tap 1k
Treset tap 0 done 0 Z0=1k TD=20m
Rterm done 0 1k
Breset reset 0 V={enabled}*((v(valid)<1 || v(done)<.5)?1:0)
Sreset uv 0 reset 0 supervisor
.model supervisor SW(Ron=100 Roff=100meg Vt=.5 Vh=.05)
Bcharge 0 sys I=(v(uv)>1.223)?min(46.805u,max(0,(v(raw)-v(sys))*.01)):0
Csys sys 0 1u
C181 safe5 0 100n
R167 sys sense 9760
R168 sense 0 9000
{shunt(guard_min,early=True,boot=True)}
* U161 slew-control abstraction supplies both monitor dividers in addition to C166.
Bload 0 sys I=(v(uv)>1.223)?2*v(sys)/18760:0
Bdet ov 0 V=(v(safe5)>1.65 && v(sense)>v(ref)+.002)?1:0
{network}
.tran 2u 170m 0 2u""",'v(raw) v(sys) v(ref) v(run) v(uv)',.170)
        print('Reference delay ms, U166 present, final RUN/SYS V',delay,enabled,rows[-1][4],rows[-1][2])
        if bool(enabled and delay<170)!=(rows[-1][2]>4.75):
            failures.append('reference startup control')
    return sorted(set(failures))


def output(latch_us,folder,pair_mohm=None):
    # TPSM53604 and TPS25947 limits. 0.1% dividers, OVLO leakage 100nA.
    def divider(top,bottom,lo,hi,leak=0,tol=.001):
        return (lo*(1+top*(1-tol)/(bottom*(1+tol)))-leak*top*(1+tol),
                hi*(1+top*(1+tol)/(bottom*(1-tol)))+leak*top*(1+tol))
    low, high = divider(10000,2430,.985,1.015)
    old_min,old_max = divider(34200,10000,1.183,1.223,1e-7)
    backup_lo,backup_hi = divider(36500,10000,1.183,1.223,1.25e-7)
    ov_min,ov_max = divider(9760,9000,2.492,2.508,15e-9,.0007)
    ov_max += .0002
    # U168 high and low trip corners include positive feedback through
    # R182. VOL=175 mV is the hot 4 mA bound used for the early screen.
    for sign in (-1,1):
        top=9760*(1+sign*.0007)
        bottom=9150*(1-sign*.0007)
        fb=523000*(1-sign*.004)
        edge=(2.5+sign*.008)*(1+top/bottom+top/fb)+sign*15e-9*top
        edge += .0002 if sign>0 else -.175*top/fb
        print('U168 trip V, corner',edge,sign)
        if sign<0:
            dump_min=edge
        else:
            print("U168 overdrive at 5.25 V mV",1000*(5.25-edge)/(1+top/bottom+top/fb))
    print("R181 sustained dissipation at held 5.25 V with failed disconnect W",
          5.25**2/(3.9*.99))

    print('Overdrive available before 5.25 V, mV',1000*(5.25-ov_max)/(1+9760*1.0007/(9000*.9993)))
    # TI TPS25947 eq. 7. Separate normal-load capability from fault protection.
    # The 3 A fault screen remains until the retail mating pair is qualified.
    def limit(r):
        return 3334*.9/(r*1.001),3334*1.1/(r*.999)
    trip_low,trip_high = limit(1240)
    minimum_r = 3334*1.1/(3*.999)
    maximum_r = 3334*.9/(3*1.001)
    print('R166 minimum ohms for fault cap', minimum_r,
          'maximum ohms for 3 A delivery', maximum_r)
    rejected = limit(976)
    print('Rejected 976 ohm limits A', *rejected)
    if not maximum_r < minimum_r or not rejected[1] > 3 > trip_high:
        raise ValueError('fault discrimination negative control failed')
    # Include contact and conductor stresses separately after the regulator.
    low -= .00005
    high += .00005
    traces = copper(CT,['/RAW5','/SYS5'],divider_spurs=True)
    # Preserve the old series comparison independently of the filled-copper solve.
    plane = 25/3.6*.01724*1.25545/(.060*.80)
    vias = 1.25545
    # Murata 25 C, 0.5 Vrms bias curve ~28 uF at 5.2 V. Use 27 for the
    # graph read-off screen, ±10% tolerance, X5R -15% temperature allowance.
    # Combined DC bias/AC amplitude, aging and thermal limits are not guaranteed.
    bulk = 4*27*.90*.85
    print('C163+C164+C171+C172 conditional uF',bulk,'per part biased minimum needed',35/(4*.9*.85))
    if bulk < 35:
        raise ValueError('buck bulk capacitance')

    # https://suddendocs.samtec.com/catalog_english/esq_th.pdf
    # Only the tail section is specified here. Uniform equivalent length
    # (mm), resistivity and hot multiplier are unqualified assumptions.
    equivalent_length=21.08
    post_factor=2*.115*equivalent_length*1.25545
    esq_posts=post_factor/(.64*.64)
    esw_posts=post_factor/(.41*.79)
    contacts,terminations=40.,10.  # unverified combined positive and return allowances
    print('Series-only copper comparison mOhm',plane+traces+vias)
    extract=runpy.run_path(str(ROOT/'tools/p4-j207-sheet.py'))['extract']
    mesh=[extract(CT,pitch) for pitch in (.1,.075,.05)]
    raw,tail,plane=[2*max(v)-min(v) for v in zip(*mesh)]
    print('Hot mesh mOhm and max plus spread',mesh,raw,tail,plane)
    fixed=45+raw+tail+plane
    old_loop=fixed+esw_posts+contacts+terminations
    print('Rejected ESW geometry control mOhm, fixed 5 V at 3 A',old_loop,5-.003*old_loop)
    if esw_posts<=esq_posts or 5-.003*old_loop>=4.75:
        raise ValueError('ESW wrong-section control lost sensitivity')
    print('ESQ conditional mOhm: posts, contacts, terminations',esq_posts,contacts,terminations)
    # A whole-loop value spans J157 copper lands to UNO Q JSPI lands and
    # back, including solder, both terminals and interfaces exactly once.
    if pair_mohm is None:
        pair_mohm=esq_posts+contacts+terminations
    elif not math.isfinite(pair_mohm) or pair_mohm<0:
        raise ValueError('invalid J157 pair resistance')
    else:
        print('Whole-pair sensitivity replaces all ESQ terms, mOhm',pair_mohm)
    print('Fixed copper + eFuse, whole JSPI pair mOhm',fixed,pair_mohm)
    post=(pair_mohm+plane)/1000
    loop=post+(45+raw+tail)/1000
    legacy = low-.003*old_loop
    print('Rejected prior 3 A hot V',legacy,'prior OV range',old_min,old_max)
    if legacy>=4.75 or old_max<=5.25:
        raise ValueError('legacy fault sensitivity')
    print('Post-switch + mating path incl return, total frozen path mOhm',post*1000+tail,loop*1000)
    after = post + tail/1000
    before = loop-after
    # U163 is a non-inverting error amplifier referred to U164. Its
    # output injects through R173 into the 1 V feedback node of U160.
    # LT6654AHS6-2.5 ±6 mV engineering allowance. Reserve
    # 1 mV input error (amplifier offset, bias and divider copper).
    # Effective Vout = B - k * Vtrim; Vtrim = G * Vsense/D - (G-1)*Vref.
    # Extrapolate the converter reference to 3 A, just as in the legacy
    # calculation. This is not a manufacturer guarantee at this load.
    states=[]
    for load in [0,.75,1.5,3]:
        results=[]
        for a,b,c,d,e,f,g,h,i in itertools.product((-.001,.001),repeat=9):
            fb=1+15*a
            base=fb*(1+10000*(1+b)/(2430*(1+c)))+d*.551
            k=10000*(1+b)/(40200*(1+e))
            gain=1+1000*(1+f)/(1-f)
            div=1+(9590/9000)*(1+.7*g)/(1-.7*g)
            reference=2.5+7*h
            series=0.0002 if i>0 else 0
            sensed=(base+k*fb+k*(gain-1)*reference-k*gain*load*series/div)/(1+k*gain/div)
            trim=(base+k*fb-sensed)/k
            # 100 mV rail allowance. Do not extrapolate an impossible
            # control voltage at the largest load.
            actual_trim=max(.1,min(4.5,trim))
            raw=base+k*(fb-actual_trim)
            sensed=raw-load*before
            results.append((sensed-load*after,sensed,raw,actual_trim))
        bounds=[(min(v),max(v)) for v in zip(*results)]
        print('Regulated screen A',load,'JSPI, SYS5, RAW5, trim V',bounds)
        states.extend(results)
    print('Guard SYS5 V',ov_min,ov_max,'RAW5 backup V',backup_lo,backup_hi)
    # C167 ±5%, plus 0.3% C0G temperature allowance. Eq 6, TPS25947.
    shortest=10*.947*1.286/2.5
    longest=10*1.053*1.741/1.2
    print('3 A overcurrent interval ms',shortest,longest,
          '3 A load energy at 5.25 V to longest interval mJ',3*5.25*longest)
    print('Nominal startup slew V/ms',2000/47000,
          'nominal time to 5 V ms',5*47000/2000)
    # Typical TLV9031 115 ns at 100 mV overdrive alone. Do not count
    # this as maximum response, nor credit U161 turnoff as instantaneous.
    print('Remaining voltage headroom V',5.25-ov_max,
          'permissible rise V/ms for 115 ns alone',(5.25-ov_max)/.000115)
    print('Frozen trim load step adverse bound V',min(r[0] for r in states[:512])-3*loop,
          'release adverse bound V',max(r[2] for r in states[-512:]))
    # Sensitivity only. Use the most adverse pre-step and release
    # conditions. C170 makes the feedback correction finite even with
    # ideal components, while C166 is 1 uF nominal before DC bias.
    # A 1.2 us input OVLO and 115 ns output supervisor are typical timings.
    # Enabling and disabling are separate in the real part. Even this
    # optimistic calculation includes the simulated latch delay and assumed 1.5 us U161 delay after EN falls.
    for slope in (.001, .01, .1, 1):
        guard_peak = min(12.66,ov_max+(.115+1.5+latch_us)*slope,backup_hi+1.2*slope)
        print('Unloaded failed-high ramp V/us',slope,'typ timing estimate V',guard_peak)
    # Open feedback drives the converter out of the regulation range.
    # Disconnected user load is a different case: no eFuse voltage drop.
    # A disconnected RAW5 sense conductor pulls VSENSE to return.
    # U163 then saturates and requests its highest raw setpoint.
    raw_open = high + 10000*1.001/(40200*.999)*1.015 + .000501
    # TPSM53604 table 6.3 COUT maximum, timing table tSS 4 ms typical.
    # Charge estimates for an ideal voltage ramp exclude load and leakage.
    # Added bulk is upstream of U161 and can still feed a fault until trip.
    max_bulk=4*47*1.1*1.15
    if max_bulk>1000:
        raise ValueError('buck COUT exceeds 1000 uF')
    print('RAW5 high uF, ramp charging mA at typical 4 ms, stored mJ at open feedback',
          max_bulk,max_bulk*raw_open/4,max_bulk*raw_open**2/2000)
    # I=C*dV/dt. This is the allowed net charging current under a
    # deliberately optimistic zero-ESR/ESL, assumed-switch-delay assumption.
    # It is NOT a bound on the prospective shorted-regulator current.
    allowed=bulk*(5.25-ov_max)/(.115+1.5+latch_us)
    print('Maximum net fault charging A before shunt with conditional capacitance and delay',allowed)
    print('Minimum ideal capacitance uF per A of excess current',
          (.115+1.5+latch_us)/(5.25-ov_max))
    print('Frozen step loop ceiling mOhm at actual low no-load corner',
          (min(r[0] for r in states[:512])-4.75)/3*1000)
    print('Zero copper/switch lower path mOhm with existing mate allowances',post*1000-plane)
    print('Open R169 or output below servo threshold requests RAW5 V',raw_open)
    print('C166 nominal 3 A hold time us with actuator disconnected',
          max(0,min(r[0] for r in states[:512])-4.75-3*after)/3)
    # Rejected option: three additional C163-type capacitors after U161.
    # Screen optimistic all-ideal step support and hot bias, then include
    # tolerance and temperature at the high energy corner. This worst-case
    # local charge would bypass both fault switches during a JSPI short.
    caplo=3*27*.90*.85
    caphi=3*47*1.10*1.15
    print('Rejected parallel bypass, screened additional uF',caplo,caphi,
          'extra support us at 3 A',caplo*max(0,min(r[0] for r in states[:512])-4.75-3*after)/3,
          'extra mJ at 5.25 V',caphi*5.25**2/2000,
          'extra mA at nominal slew',caphi*2000/47000)
    print('R179 C165 nominal RC us',100*47e-3,
          'nominal charging mA per uF downstream',2000/47000)
    print('Active R166 limit A',trip_low,trip_high,
          'fast-trip nominal multiple screening estimate A',2*trip_low,2*trip_high)
    print('3 A timer action mJ above minimum limit alone',
          (3-trip_low)*5.25*longest,'U161 conduction mJ',3**2*.045*longest)
    failures=[]
    if trip_high>3 or trip_low*2<=3:
        failures.append('U161 steady-state fault or fast-trip threshold')
    if min(r[0] for r in states)<4.75 or max(r[0] for r in states)>5.25:
        failures.append('3 A hot 4.75–5.25 V settled screen')
    if ov_min<=max(r[1] for r in states) or ov_max>5.25:
        failures.append('SYS5 guard discrimination')
    if backup_lo<=max(r[2] for r in states):
        failures.append('RAW5 nuisance shutdown')
    if trip_low<3:
        failures.append('UNO peak duration, energy and repetition versus C167 blanking')
    if raw_open>=backup_lo:
        failures.append('startup margin at saturated correction output')
    failures.extend(transient(folder,bulk,before,after,ov_min,dump_min))
    peak=failed_high(folder,bulk,ov_max,backup_hi,max(r[0] for r in states[:512]))
    # The 115 ns value is typical at 100 mV overdrive. Include all
    # detector delay and reduced-capacitance sensitivities in acceptance.
    if peak>5.25:
        failures.append('voltage-triggered no-load 1 A RAW5 fault')
    if backup_hi>5.25:
        failures.append('failed-high containment including delay, startup and feedback loss')
    if min(r[0] for r in states[:512])-3*loop<4.75 or max(r[2] for r in states[-512:])>5.25:
        failures.append('finite-loop load step and release, compensation stability')
    return failures


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--pair-mohm',type=float,
                     help='replace all J157/JSPI connector and joint estimates with total loop mOhm')
    args=cli.parse_args()
    parent=args.out.expanduser().resolve()
    if not parent.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()):
        raise ValueError('Select a private evidence directory under ~/.domino')
    folder=Path(tempfile.mkdtemp(dir=parent))
    print('Evidence',folder)
    live_inputs(folder)
    holds=[]
    try:
        source(folder)
    except ValueError as exc:
        holds.append(f'Source failed: {exc}')
        print('OPEN',holds[-1])
    print('Q171 isolation timing and Q172 base loading unqualified. No fault clearing credit.')
    holds.extend(output(latch(folder),folder,args.pair_mohm))
    for issue in holds:
        print('OPEN',issue)
    raise SystemExit(int(bool(holds)))
