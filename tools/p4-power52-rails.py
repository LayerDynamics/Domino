"""P52 ngspice startup demand and pre-switch capacitor sensitivity.

Run python3 -B tools/p4-power52-rails.py. KiCad CLI exports both schematics.
This is an unbounded demand model. No current clipping, silicon SOA, contact
bounce, cable inductance, source foldback or closed-loop converter dynamics.
AUXOFF releases after its own ramp. Downstream power-on time is a hypothesis,
not an effect of that signal. Reject early load and late servo inhibit failures.

TI TPS25947 §§6.5, 7.3 and TPS22811 §§6.5, 7.3.3 (including IMON grounded)
https://www.ti.com/lit/ds/symlink/tps25947.pdf
https://www.ti.com/lit/ds/symlink/tps22811.pdf
TI TPSM63610 §6.5 https://www.ti.com/lit/ds/symlink/tpsm63610.pdf
See Power51.md for inherited line, load, efficiency, temperature and cable budgets.
"""
import argparse
import hashlib
import math
import os
from pathlib import Path
import re
import runpy
import subprocess
import tempfile
import zipfile
import xml.etree.ElementTree as ET

POWER = Path(__file__).resolve().parents[1]/'electronics/DominoP4/Power'
P51 = runpy.run_path(str(POWER/'Startup51/qualify.py'))
HF = P51['HF']
LIMIT = {k:P51['bounds'](r)[0] for k,r in P51['ILM'].items()}
LIMIT.update(total=min(P51['STACK']['MATE_A'],HF['SOURCE_A']),ft=HF['FUSE_A'],fh=HF['FUSE_A'])
def head_ramp(nf, slow=False):
    # Raw5 supplies full linear-switch current while LCD5 rises. No credit
    # for reduced LCD consumption at low voltage. 470 uF plus C54 at +20%.
    slope = (.81 if slow else 3.82)/(nf*(1.05 if slow else .95))
    charge = .5652*slope
    watts = lambda a: 25/.9 + 10.8*(5.1*a/(.8*(10.8-.7))+.010)
    return 5.1/slope, watts(1+charge), watts(1)


# Retain the legacy 33 nF held-current overload stimulus for older decks.
PANEL = 1 + 471e-6*1.2*3.82e-6/(33e-9*.95)
HEAD = 25/.9 + 10.8*(5.1*PANEL/(.8*(10.8-.7))+.010)


MODEL = POWER.parents[2]/'mechanical/domino-p4-electronics.FCStd'
PANEL_SPEC = runpy.run_path(str(POWER/'Panel51/check.py'))


def installed_pairs(model):
    """Read saved centerlines. Pair totals include both terminal entries."""
    with zipfile.ZipFile(model) as archive:
        doc = ET.fromstring(archive.read('Document.xml'))
    def length(name):
        node = doc.find(f'./ObjectData/Object[@name="{name}"]/Properties/'
                        'Property[@name="RouteLength"]/Float')
        if node is None:
            raise ValueError('missing route '+name)
        mm = float(node.get('value'))
        if not math.isfinite(mm) or mm <= 0:
            raise ValueError(('invalid route',name,mm))
        return mm
    def pair(prefix,extra,ends=('Supply','Return')):
        return sum(length(prefix+e)+extra for e in ends)
    # Both supply sections straddle the inline fuse. The return is independent.
    def lower(branch):
        return sum(length('DC'+branch+leg) for leg in ('Feed','Fused','Return'))
    # J501 and J101 stripped sections already included. J414 ends at pad.
    # Clamp engagement 2.9 mm per conductor beyond straight or bent entry.
    mm = dict(common=pair('DistributionLead',0),
              control_in=pair('StartupInput',.05+math.pi*9.05/2+2.9),
              control_out=pair('Vin',3.7+2.9,('Lead','Return')),
              motor_in=pair('MotorInput',10+2.9),
              fm=lower('Motor'),
              ft=lower('Torso')+pair('InputLead',0,('1','2')),
              motor_out=pair('MotorOutput',10+2.9),
              command=pair('LinkMotor',10+2.9,('0','1')))
    print('Installed minimum pair cuts mm excluding extra service slack', mm)
    wire = {k:v*PANEL_SPEC['HOT_MOHM_M']/1e6 for k,v in mm.items()}
    # J703 to J101 uses the lower resistance pair. Include 80 mm total
    # service stock before reserving residual loss for contacts and aging.
    wire['motor_out'] = (mm['motor_out']+80)*26e-6
    return wire


WIRE = installed_pairs(MODEL)
# Unmeasured hot allocations. Keep original 24 mOhm limit including
# four terminations (3 mOhm each) and charge all remaining slack at limit.
CONTACTS = .012
def motor_pair(total):
    slack = total-WIRE['motor_out']-CONTACTS
    if slack < 0 or not math.isfinite(slack):
        raise ValueError(('motor wire and contacts exceed pair budget',total))
    return [f'Rwire out crimp {WIRE["motor_out"]}',f'Rpair crimp lead {CONTACTS+slack}']


def netlist(folder, board):
    sch = POWER/board/(board+'.kicad_sch')
    xml = folder/(board+'.xml')
    digest = hashlib.sha256(sch.read_bytes()).hexdigest()
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,sch],
                   check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if digest != hashlib.sha256(sch.read_bytes()).hexdigest():
        raise RuntimeError('Concurrent change '+str(sch))
    print(board, digest)
    doc = ET.parse(xml)
    values = {c.get('ref'):c.findtext('value') for c in doc.findall('./components/comp')}
    pins = {f"{n.get('ref')}.{n.get('pin')}":net.get('name')
            for net in doc.findall('./nets/net') for n in net.findall('node')}
    return values,pins


def verify(values,pins):
    # Use the current filter, inhibit and raw-rail pin sets even when running
    # the historical demand cases independently.
    runpy.run_path(str(Path(__file__).with_name('p4-power54-rails.py')))['verify'](values,pins)


def solve(folder,name,deck,metrics):
    cir = folder/(name+'.cir')
    cir.write_text('\n'.join([name,*deck,'.control','run',
                              *[f'meas tran {k} {v}' for k,v in metrics.items()],
                              'quit','.endc','.end','']))
    log = cir.with_suffix('.log')
    with log.open('w') as out:
        subprocess.run(['ngspice','-n','-b',cir],cwd=folder,stdout=out,stderr=subprocess.STDOUT,check=True)
    raw = log.read_text()
    if re.search(r'(?im)\b(error|failed|fatal|aborted|singular|warning)\b',raw):
        raise ValueError(log)
    result = {}
    for key in metrics:
        matches = re.findall(r'(?m)^'+key+r'\s*=\s*([-+.eE0-9]+)',raw)
        if len(matches)!=1 or not math.isfinite(float(matches[0])):
            raise ValueError((log,key))
        result[key] = float(matches[0])
    return result


def ramp(start, duration):
    return f'min(1,max(0,(time-{start}m)/{duration}m))'


def run(folder,name,step,vin=11.34,pair=.090,gate=.0084,early=1.,servo=4.41,slow=False,
        cap=148.,stall=False,hold=False,head=HEAD,torso=.110,installed=True,head_path=None,aging=0.,legacy_motor=False, fm_pair=.130, inlet_pair=.0,split=False,motor_v=5.21,stress_a=None, screened=False, tail_extra=0., lcd=None, edge_ms=79., network=None):
    # Both hot switches and both branches return drawn current to the source.
    # RON at 3 A is extrapolated near 3.23 A. Assumes no precharged outputs.
    rate=(.81/(2.7*1.05) if slow else 3.82/(2.7*.95))
    gate_rate=(1.4/(3.9*1.05) if slow else 5.7/(3.9*.95))
    release=1+vin/rate
    ready=release+vin/gate_rate
    motor=60+vin/rate
    ss=(2.7 if slow else 1.6)/.9
    end=max(ready,motor+ss+5.75)+15
    if lcd:
        nf, corner, delay = lcd
        duration, peak, steady = head_ramp(nf,corner)
        finish = ready+delay+duration
        end = max(end,finish+5,edge_ms+6)
    # Unscreened historical cases remain reference stimuli only.
    # The shared 20 mOhm and motor input 125 mOhm allocations already
    # include terminations and relay. Add routed conductor losses explicitly.
    w = WIRE if installed else dict.fromkeys(WIRE,0.)
    ra = (CONTACTS if installed else .005)+w['control_in']
    rm = .125+w['motor_in']
    # Source guarantee referenced to loaded split point if inlet_pair=0.
    # Independent return losses lumped with positives, both directions counted.
    # Preserve original switch/contact and old motor route allowance. Charge
    # separate upstream motor fuse plus pair budget fm_pair in place of FT.
    # The FT and FM pair allocations cover the fuse, holder, wire and
    # connectors together. Model actual wire in series with the remaining
    # allocation so the entire hot budget is charged exactly once. Keep at
    # least the same non-wire reserve as FH plus 80 mm extra pair stock.
    def branch(label, budget):
        routed = w[label]
        if not installed or (label == 'fm' and not split):
            return budget, []
        total_wire = routed + 80 * PANEL_SPEC['HOT_MOHM_M']/1e6
        spare = budget - total_wire
        if not math.isfinite(spare) or spare < PANEL_SPEC['FIXED_HOT_OHM']:
            raise ValueError(('branch allocation exceeded', label, total_wire, budget))
        return spare, [f'R{label}wire {label} {label}end {total_wire}']
    ft, ftwire = branch('ft',torso)
    fm, fmwire = branch('fm',fm_pair if split else 1e-8)
    ftstart = 'ftend' if ftwire else 'ft'
    fmstart = 'fmend' if fmwire else 'fm'
    deck=[f'Vmain source 0 {vin}',f'Rin source src {max(1e-8,inlet_pair)}',
          'Vft src ft 0','Vfh src fh 0',f'Rfh fh hin {pair}',
          *ftwire, f'Rft {ftstart} tee {ft+.020+w["common"]}',f'Ra tee ain {ra}',
          'Vfm src fm 0' if split else 'Vfm tee fm 0',
          *fmwire, f'Rfm {fmstart} motorstub {fm}',f'Rm motorstub minput {rm}']
    if stress_a is not None:
        # Independent split test load, outside the installed branches.
        before, after = stress_a
        if not split or not all(math.isfinite(i) and i >= 0 for i in stress_a):
            raise ValueError('invalid load-step stimulus')
        deck.append(f'Itest src 0 PWL(0 {before} {edge_ms}m {before} {edge_ms+.01}m {after})')
    if head_path:
        # Loop-equivalent resistances include return. Assign all unknown losses
        # upstream, and the full simultaneous demand to the selected endpoint.
        # Keep the original lumped cases as independent conservative controls.
        feed, neck, tail = PANEL_SPEC['installed_head_mm']()[head_path]
        wire_model = 'distribution_limits' if screened else 'installed_head_ohms'
        rfeed, rneck, rtail = PANEL_SPEC[wire_model]()[head_path]
        residual = PANEL_SPEC['FIXED_HOT_OHM'] + (pair - PANEL_SPEC['NEW_HOT_OHM'])
        if screened:
            if tail_extra < 0:
                raise ValueError('invalid additional resistance')
            rtail += tail_extra
            residual = PANEL_SPEC['BUILD_FIXED']
            if not math.isclose(pair,residual+rfeed+rneck+rtail+aging):
                raise ValueError('screened pair disagrees with segment sum')
        if not installed or not (residual > 0 and min(rfeed,rneck,rtail) > 0 and aging >= 0):
            raise ValueError('invalid installed head resistance budget')
        deck.remove(f'Rfh fh hin {pair}')
        deck += [f'Rterminations fh entry {residual+aging}',
                 f'Rfeed entry hin {rfeed}', f'Rneck hout splice {rneck}',
                 f'Rbranch splice remotehead {rtail}']
        print(head_path, 'CAD_mm',feed,neck,tail,'hot_nonwire_ohm',residual,'aging_ohm',aging)
    if installed:
        deck += [f'Rcontrol aout j414 {CONTACTS+w["control_out"]}']
    for s,start,supply in [('h',1,'hin'),('a',1,'ain'),('m',60,'minput')]:
        # 1 uF intermediate and aggregate 21 uF motor converter input.
        drop=f'max(0,v({supply})-max(0,(time-{start}m)*{rate*1000}))'
        deck += [f'B{s} {supply} {s}reg V={drop}',f'Vs{s} {s}reg {s}s 0',
                 f'R{s}on {s}s {s}mid 45m',f'C{s}mid {s}mid 0 {21 if s=="m" else 1}u']
        if s=='m':
            continue
        # Approximate AUXOFF low during the first ramp, release in the fastest
        # possible case at its end. Divider uses high rising threshold and leakage.
        deck += [f'R{s}up {s}mid {s}arm 68068',f'R{s}dn {s}arm 0 9990',
                 f'I{s}leak {s}arm 0 3.1u',
                 f'B{s}clamp {s}arm 0 I=v({s}arm)*(time<{release}m)',
                 f'B{s}gate {s}mid {s}sw V=max(0,v({s}mid)-max(0,(time-{release}m)*{gate_rate*1000})*(v({s}arm)>1.224))',
                 f'R{s}gate {s}sw {s}out {gate}',f'C{s}out {s}out 0 {cap if s=="h" else 101}u']
        power=head if s=='h' else 5*(1.5+.25)/.85
        demand=ramp(release+vin/gate_rate*(early if s=='h' else 1),.3)
        load = 'j414' if installed and s=='a' else s+'out'
        if lcd and s=='h':
            # Independent load timing after Startup51 release. Preserve 25 W compute
            # demand and 1 A LCD. Only capacitor current ends when the ramp ends.
            deck.append(f'Vcharge charging 0 PWL(0 0 {ready+delay}m 0 {ready+delay+.001}m 1 {finish}m 1 {finish+.001}m 0)')
            power = f'({head/peak}*({steady}+{peak-steady}*v(charging)))'
        if head_path and s=='h':
            load = 'remotehead'
        if network and s=='h':
            if not (lcd and screened and head_path=='HeadAudio' and cap==1):
                raise ValueError('split network requires local C805 only and screened J206')
            network(deck, demand, head/peak, ready)
            continue
        deck += [f'B{s}load {load} 0 I={power}*{demand}/max(v({load}),1)']
    frac=ramp(motor,ss)
    runload=ramp(motor if stall else motor+ss+3.75+2,.1)
    charge=.0006681*1.2*motor_v/(ss*.001)
    power='0' if hold else f'{motor_v}*{frac}*(.15+{servo-.15}*{runload}+{charge}*(time<{motor+ss}m))/.85'
    deck += [f'Bmload mmid 0 I=({power})/max(v(mmid),1)',f'.tran {step}u {end}m 0 {step}u']
    metrics={'split_v':'min v(src)','fm':'max i(vfm)','total':'min i(vmain)','ft':'max i(vft)','fh':'max i(vfh)',
             **{s:f'max i(vs{s})' for s in 'ham'},
             **{'min_'+s:f'min v({s}) from={end-5}m to={end}m' for s in ('hout','aout','mmid','tee')},
             'arm':'max v(harm)','mid_time':'when v(hmid)=5 rise=1','gate_time':'when v(hout)=5 rise=1'}
    if installed:
        metrics['min_j414']=f'min v(j414) from={end-5}m to={end}m'
    if head_path:
        metrics['min_remote']=f'min v(remotehead) from={end-5}m to={end}m'
    if lcd:
        metrics.update(loaded_remote=f'min v(remotehead) from={ready+.3}m to={end}m',
                       loaded_out=f'min v(hout) from={ready+.3}m to={end}m',
                       edgepeak=f'max i(vsh) from={edge_ms}m to={edge_ms+2}m',
                       settled=f'avg i(vsh) from={end-2}m to={end}m')
    if network:
        metrics.update(j51=f'min v(j51) from={ready+.3}m to={end}m',
                       buck=f'min v(buck) from={ready+.3}m to={end}m',
                       panel_current='max i(vpanel)')
    vals=solve(folder,name+str(step),deck,metrics)
    vals['total'] *= -1
    limits = dict(LIMIT,m=P51['bounds'](1020)[0]) if legacy_motor else LIMIT
    if split:
        limits=dict(limits,total=12.,fm=4.)
    faults=[key for key,v in limits.items() if vals[key]>=v]
    if min(vals['min_hout'],vals.get('min_remote',math.inf))<10.8 or vals['min_tee']<10.8: faults.append('uv')
    if min(vals['min_aout'],vals.get('min_j414',math.inf))<10.8: faults.append('audio_guard')
    if vals['min_mmid']<10.04: faults.append('motor')
    if vals['arm']<1.224 or vals['mid_time']>=vals['gate_time']: faults.append('sequence')
    print(name,step,vals,faults,flush=True)
    return vals,faults


def edge(folder,us,ns):
    # Independent sensitivity, not a model of the adapter. Uncontrolled input
    # capacitance before the pass FETs, with +20% tolerance and high line.
    # Motor case represents relay make into an initially empty C702.
    deck=[f'Vplug p 0 PWL(0 0 {us}u 12.66)', 'Rh p hin 90m', 'Ch hin 0 120n',
          'Ra p ain 135m','Ca ain 0 120n',
          f'Vk k 0 PWL(0 0 {us}u 12.66)','Rk k kin 255m','Ck kin 0 1.2u',
          f'.tran {ns}n {us+5}u 0 {ns}n']
    v=solve(folder,f'plug_{us}_{ns}',deck,{'plug':'min i(vplug)','contact':'min i(vk)'})
    return {k:-x for k,x in v.items()}


def protected_head_cases():
    """Apply the screened plug voltage to both branches and retain unscreened faults."""
    panel = PANEL_SPEC
    limits = dict(vin=panel['SOURCE'], pair=panel['WIRE_TARGET'], split=True)
    paths = []
    for branch in panel['installed_head_mm']():
        initial = dict(limits, head_path=branch, pair=panel['NEW_HOT_OHM'])
        aged = dict(initial, aging=panel['AGING_OHM'])
        paths.extend([
            (branch+'_hot',initial,set()),
            (branch+'_aged',aged,set()),
            (branch+'_aged_slow',dict(aged,slow=True),set()),
            (branch+'_old_hot_plus_aging',dict(aged,pair=panel['WIRE_TARGET']),{'uv','h'}),
        ])
    return paths + [
        ('protected_low',limits,set()),
        ('protected_slow',dict(limits,slow=True),set()),
        ('protected_high',dict(limits,vin=12.66),set()),
        ('protected_unscreened',dict(limits,vin=panel['UNSCREENED']),{'h','uv'}),
        # Preserve the original undervoltage regression at its original input.
        ('protected_loss',dict(limits,vin=11.85,pair=.30),{'h','uv'}),
        ('protected_loss_new_floor',dict(limits,pair=.35),{'h','uv'}),
        ('protected_early',dict(limits,early=.6),{'h','fh'}),
    ]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'p52-rails')
    base=parser.parse_args().out.expanduser().resolve()
    if not base.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()):
        raise ValueError('Choose an output directory under ~/.domino')
    base.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(dir=base))
    print(folder,flush=True)
    values,pins=netlist(folder,'Motor51')
    sv,sp=netlist(folder,'Startup51')
    values.update(sv)
    pins.update(sp)
    verify(values,pins)
    for pin,bypass in [('U803.6','U803.5'),('U804.1','U804.2'),('U702.6','U702.5'),
                       ('J701.1','J702.1')]:
        try:
            verify(values,{**pins,pin:pins[bypass]})
        except ValueError:
            print('Rejected injected short',pin,bypass)
        else:
            raise ValueError(pin)
    print('Limits',LIMIT,'A. Worst head W',HEAD)
    # Apply a conservative additional 10.8 V guard at J804 as well as the
    # inherited tee and head criteria. Compare a 110 mOhm torso target with
    # the unchanged 120 mOhm budget. These are required measurements.
    cases=[
        ('hot',{},set()),('high',{'vin':12.66},set()),('slow',{'slow':True},set()),
        ('idle',{'hold':True},set()),
        ('old_torso',{'torso':HF['MAX_PAIR_OHM']},{'audio_guard'}),
        ('old_head',{'pair':HF['MAX_PAIR_OHM']},{'h','uv'}),
        ('early_head',{'early':.6},{'h','fh'}),
        ('bulk',{'cap':3000},{'h','fh'}),
        ('early_stall',{'stall':True},{'total','ft','m'}),
        ('high_servo',{'servo':5.22},{'m','ft','audio_guard'}),
        ('old_high_servo',{'servo':5.22,'torso':HF['MAX_PAIR_OHM']},{'m','ft','audio_guard','uv'})]
    cases=[('legacy_'+n,dict(o,installed=False,legacy_motor=True),f) for n,o,f in cases]
    cases.extend(protected_head_cases())
    for name,options,expected in cases:
        coarse=None
        for step in (2,1):
            vals,faults=run(folder,name,step,**options)
            if not expected.issubset(faults) or (not expected and faults):
                raise ValueError((name,faults,expected))
            if coarse:
                for key,x in vals.items():
                    tol=2e-6 if key.endswith('_time') else .005
                    if abs(coarse[key]-x)>tol:
                        raise ValueError((name,key,coarse[key],x))
            coarse=vals
    for us in (.5,5,20):
        first=edge(folder,us,2)
        second=edge(folder,us,1)
        print('Capacitor-only peak A for linear edge us',us,second)
        if any(abs(first[k]-second[k])>.005 for k in first):
            raise ValueError(('edge timestep sensitivity',us))
        if (second['contact']>=HF['FUSE_A']) != (us==.5):
            raise ValueError(('contact sensitivity',us))
    print('PASS conditional P52 demand model and expected failures.')
    print('OPEN pre-eFuse contact pulse, converter onset, SOA, protection timing and measured hot losses.')


if __name__=='__main__':
    main()
