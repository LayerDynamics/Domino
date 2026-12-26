"""P53, Motor51 conditional protection tests. Run from repository root.

KiCad XML is checked before solving. Preserves P52 demand and failed controls
and adds separate C702 make, U701 PG, U704 startup, hot loss and OVLO cases.
These are sensitivity calculations, not a device macromodel or a release gate.
No assurance for source impedance, MLCC derating, contact bounce, transient
ratings, thermal limits, reverse current, PG leakage or actuator timing.

TI TPSM63610 §§6.1/6.5 https://www.ti.com/lit/ds/symlink/tpsm63610.pdf
TI TLV431A §§5.3/5.6 https://www.ti.com/lit/ds/symlink/tlv431.pdf
TI TPS25947 §§6.5–6.6 https://www.ti.com/lit/ds/symlink/tps25947.pdf
TI TPS25981 §§6.3–6.7/7.3.2 https://www.ti.com/lit/ds/symlink/tps25981.pdf
XL330-M288-T https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/
"""
import argparse
import hashlib
import os
from pathlib import Path
import runpy
import tempfile

P52 = runpy.run_path(str(Path(__file__).with_name('p4-power52-rails.py')))
solve = P52['solve']
VHI = 12.66
# Constrain both FB bias directions and include full 0.1% matched-leg budgets.
def vout(sign):
    high = 100000 * (1 + .001 * sign)
    low = 24300 * (1 - .001 * sign)
    return (1 + .015 * sign) * (1 + high / low) + sign * 50e-9 * high


def ensure(test, detail):
    if not test:
        raise ValueError(detail)


def verify(values, pins):
    """Reject missing connections and extra branches that could bypass protection."""
    def net(*terms):
        label = pins[terms[0]]
        actual = {k for k,v in pins.items() if v == label}
        ensure(set(terms) == actual, (label, actual ^ set(terms)))

    for r, v in {
        'R714':'31k6', 'R715':'4R7', 'R716':'11k', 'R717':'3k52',
        'R718':'1k01', 'R720':'10k', 'R721':'100k', 'R719':'1k10', 'C710':'1n8', 'C711':'4u7',
        'U705':'TLV431AIDBZR', 'D702':'PMEG4030ER', 'C712':'100n', 'U704':'TPS259814LRPWR',
    }.items():
        ensure(values[r].split()[0] == v, (r, values[r], v))
    for n in [712,713,714,716,717,718,719,720,721]:
        ensure('0.1%' in values[f'R{n}'].split(), ('tolerance',n))
    ensure('1%' in values['R715'].split(), 'R715 tolerance')
    for n in [706,707,708,709,710,711,712]:
        ensure('25V' in values[f'C{n}'].split(), ('fault voltage',n))
    net('R715.2','C702.1')
    net('R715.1','U702.5','K701.14','R702.2','R703.1','R705.1')
    net('U701.13','R714.1','R716.1','TP701.1','U704.1')
    net('R717.2','R718.1','U704.2','U705.2','R720.1')
    net('R720.2','R721.1','U705.1')
    net('R719.1','U704.9')
    net('C710.1','U704.7')
    net('U704.6','C711.1','J703.2','D702.1')
    net('U704.5','U701.5','U701.9','U701.10','R712.1','R714.2','R717.1','C712.1',
        *(f'C{n}.1' for n in range(706,710)))
    gnd = pins['J703.1']
    for pin in ['D702.2','U705.3','R721.2','U704.8','R716.2','R718.2','R719.2','C710.2','C711.2','C712.2']:
        ensure(pins[pin] == gnd, (pin,gnd))

    # P52 Startup51 and preserved motor branch connectivity.
    def value(ref, expected):
        if values[ref].split()[0] != expected:
            raise ValueError((ref, expected, values[ref]))
    def same(*terms):
        labels = {pins[t] for t in terms}
        if len(labels)!=1:
            raise ValueError(('disconnected',terms,labels))
        return next(iter(labels))
    distinct=[]
    for i in (0,1):
        f,g = f'U{801+i}',f'U{803+i}'
        j,k = f'J{801+2*i}',f'J{802+2*i}'
        r,c = f'R{80+i}',f'C{80+i}'
        value(f,'TPS259470LRPWR')
        value(g,'TPS22811LRPWR')
        for n,v in enumerate(['75k','10k','105k','10k','1820' if i else '920','68k','10k'],1):
            value(r+str(n),v)
        for n,v in enumerate(['100n','2n7','1u','3n9','1u'],1):
            value(c+str(n),v)
        distinct.extend([
            same(j+'.2',f+'.5',r+'1.1',r+'3.1',c+'1.1'),
            same(f+'.6',g+'.5',r+'6.1',c+'3.1'),
            same(g+'.6',k+'.2',c+'5.1'),
            same(f+'.1',r+'1.2',r+'2.1'),same(f+'.2',r+'3.2',r+'4.1'),
            same(f+'.3',g+'.1',r+'6.2',r+'7.1'),same(f+'.9',r+'5.1'),
            same(f+'.7',c+'2.1'),same(g+'.7',c+'4.1'),
            same(j+'.1',k+'.1',f+'.8',g+'.2',g+'.8',g+'.9',
                 *(c+str(t)+'.2' for t in range(1,6)),*(r+str(t)+'.2' for t in (2,4,5,7)))])
    if len(set(distinct))!=len(distinct):
        raise ValueError('Startup channels shorted or gate bypassed')
    for r,v in {'C701':'2n7','C702':'1u','C703':'1u','C704':'10u','C705':'10u',
                'R707':'1k02','R708':'61k9','R709':'10k','U702':'TPS259470LRPWR',
                'U701':'TPSM63610RDFR'}.items():
        value(r,v)
    legs = [same('U702.5','R715.1','K701.14'),same('U702.6','U701.1','U701.18','C703.1',
              'C704.1','C705.1','R708.2'),same('U702.3','R708.1','R709.1','U701.17'),
            same('U702.9','R707.1'),same('U702.7','C701.1'),
            same('K701.11','J702.2'),same('U701.8','R712.2','R713.1'),
            same('U701.9','U701.10','R712.1','U704.5',*(f'C{n}.1' for n in range(706,710))),
            same('K701.A1','R701.2','D701.1','J701.2'),
            same('K701.A2','U703.2','D701.2','J701.1'),
            same('J702.1','J703.1','U702.8','U701.19','U701.20','U703.3','Q701.2',
                 'R707.2','R709.2','R713.2',*(f'C{n}.2' for n in range(701,710))),
            same('U703.4','Q701.1','R702.1'),same('Q701.3','U702.1','R703.2','R704.2')]
    for n in range(706,710):
        value(f'C{n}','47u')
    value('R712','100k')
    value('R713','24k3')
    if len(set(legs))!=len(legs):
        raise ValueError('Motor input bypass')


def make(folder, edge, ns):
    """Worst low series tolerance, +20% capacitor at high line. Replay K701 closure."""
    deck = [f'Vfeed src 0 PWL(0 0 {edge}u {VHI})', 'Rloop src sw12 255m',
            'R715 sw12 cin 4.653', 'C702 cin 0 1.2u',
            'Bpower watts 0 V=(v(sw12)-v(cin))^2/4.653',
            f'.tran {ns}n {edge+55}u 0 {ns}n']
    res = solve(folder, f'make_{edge}_{ns}', deck,
                {'peak':'min i(vfeed)', 'pulse':'max v(watts)', 'energy':'integ v(watts)'})
    res['peak'] *= -1
    return res


def sequence(folder, step, hold=False, slow=False, pair=.024, voltage=None):
    # Conditional linear output ramp. PG held low using the specified maximum
    # sink resistance, released after the raw supply settles, then pulled low
    # again. This tests the electrical interlock, not a communications inhibit.
    raw = vout(-1) if voltage is None else voltage
    ss = (2.7 if slow else 1.6) / .9
    release = ss + (3.75 if slow else 1.2)
    rate = 1.4/(1.8*1.05) if slow else 5.7/(1.8*.95)
    start = release + raw/rate + .5
    stop = start + 2
    deck = [
        f'Vbuck motor 0 PWL(0 0 {ss}m {raw})',
        'R714 motor pg 31631.6', 'R716 pg 0 10989', 'Ileak pg 0 100n',
        'Vreset reset 0 1' if hold else
        f'Vreset reset 0 PWL(0 1 {release}m 1 {release+.001}m 0 {stop}m 0 {stop+.001}m 1)',
        'Sreset pg 0 reset 0 od', '.model od sw(ron=125 roff=1e10 vt=.5)',
        # Internal slew control proxy. Prevent active reverse discharge of the
        # load capacitor from the ideal ramp source after PG drops.
        f'Bdv motor gate V=max(0,v(motor)-max(0,(time-{release}m)*{rate*1000}))',
        'Vsense gate s 0', 'Sgate s out pg 0 pass',
        '.model pass sw(ron=.0084 roff=1e10 vt=1.17 vh=.054)',
        'C711 out 0 5.64u', *P52['motor_pair'](pair), 'Lpair lead remote 500n',
        'Resr remote cap 60m', 'C101 cap 0 564u', 'C102 remote 0 12.12u',
        'D702 0 out schottky', '.model schottky d(is=1u rs=.025)',
        # Idle is an assumption. Full demand starts only after OUT5 settles.
        f'Bservo remote 0 I=min(1,v(remote)/1)*(.15+4.26*{P52["ramp"](start,.1)})',
        f'.tran {step}u {stop+1}m 0 {step}u']
    return solve(folder, f'seq_{raw}_{pair}_{hold}_{slow}_{step}', deck, {
        'pg':'max v(pg)', 'pre':'max v(remote) to='+str(release)+'m',
        'peak':'max i(vsense)', 'dropout':f'max i(vsense) from={stop+.02}m',
        'charge':f'max i(vsense) to={start}m',
        'rail':f'min v(remote) from={start}m to={stop-.1}m',
        'minout':'min v(out)',
        'residual':f'find v(remote) at={stop+.01}m'})


def failure(folder, ns, delay=1.2, resistance=.255, disabled=False, inductance=2.2, local=2.2,
            stored=False, limit_at=None):
    """U701 high-side short while already enabled, open load, PG stuck high.

    A matched line delays OVLO sensing. The FET opens ideally after that delay.
    TI tOVLO is typical to *start* of fall. Sweep longer delays and lower
    source impedance. No upstream trip or current limiting credited.
    U705 is a static clamp proxy above the detector threshold.
    """
    hi = vout(1)
    metrics = {}
    if stored:
        # Sensitivity with precharged U701 input caps and optional U702 trip.
        # 25 mOhm of total fault path assigned to the failed high-side switch.
        # Credit only in this scenario: 500 ns typical to onset of current
        # reduction at 3x ILIM, then instant ideal clipping. Real settling may
        # take much longer. Threshold timing comes from the paired unclipped run.
        imax = P52['P51']['bounds'](1020)[1]
        feed = f'max(0,v(src,store)/{resistance-.025})'
        clock = 'Vclip clip 0 0'
        if limit_at is not None:
            clock = f'Vclip clip 0 PWL(0 0 {limit_at} 0 {limit_at+1e-9} 1)'
            feed = f'min({feed},(v(clip)>.5)?{imax}:1000)'
        deck = [clock, f'Vfault src 0 {VHI}', f'Bfeed src store I={feed}',
                'C703 store 0 1u', 'C704 store 0 10u', 'C705 store 0 10u',
                f'Vdrop store drain PWL(0 {VHI-hi} 5u {VHI-hi} 5.05u 0)',
                'Rfault drain sw .025']
        metrics.update(trigger=f'when i(vfault)={-3*imax} fall=1',
                       discharge='min v(store)')
    else:
        deck = [f'Vfault src 0 PWL(0 {hi} 5u {hi} 5.05u {VHI})',
                f'Rfault src sw {resistance}']
    deck += [
        f'Lbuck sw raw {inductance}u', 'Craw raw 0 94u',
        'R717 raw ov 3523.52', 'R718 ov 0 1008.99', 'Ileak ov 0 .1u',
        'R720 ov ref 9990', 'R721 ref 0 99900', 'Iref ref 0 .9u',
        'Bshunt ov 0 I=max(0,(v(ov)-1.405)/2)',
        'Ebuf buf 0 ov 0 1', f'Tsense buf 0 delayed 0 z0=1k td={delay}u', 'Rterm delayed 0 1k',
        'Rshort raw out .006' if disabled else 'Scut raw out 0 delayed cut on',
        '.model cut sw(ron=.006 roff=1e10 vt=-1.17 vh=.054)',
        f'C711 out 0 {local}u', *P52['motor_pair'](.024), 'Lpair lead remote 500n',
        'Resr remote cap 60m', 'C101 cap 0 376u', 'C102 remote 0 8.08u',
        'D702 0 out schottky', '.model schottky d(is=1u rs=.025)',
        f'.tran {ns}n 125u 0 {ns}n']
    return solve(folder, f'fault_{ns}_{delay}_{resistance}_{disabled}_{inductance}_{local}_{stored}_{limit_at}', deck, {
        **metrics,
        'raw':'max v(raw)', 'peak':'max v(remote)', 'terminal':'max v(out)',
        'trip':'when v(ov)=1.224 rise=1', 'delay':'when v(delayed)=1.224 rise=1',
        'current':'min i(vfault)', 'ovmax':'max v(ov)', 'minout':'min v(out)'})


def bounds():
    # TLV431AI limits. Model off-state + 0.9 uA reference bias as sensitivity.
    # Effective 1.01k || (10k+100k). Bound both directions of bias and leakage.
    vmin, vmax = vout(-1), vout(1)
    n = 1 / (1/1010 + 1/110000)
    vlo = 1.176*(1+3520*.999/(n*1.001)) - 1.1e-6*3520*.999
    vhi = 1.224*(1+3520*1.001/(n*.999)) + 1.1e-6*3520*1.001
    reset = 1.116*(1+3520*1.001/(n*.999)) + 1.1e-6*3520*1.001
    print('Raw V bounds', vmin, vmax, 'OVLO rising V', vlo, vhi, 'max falling V', reset)
    ensure(vmax < vlo < vhi < 6, 'OVLO window')
    # Below minimum clamp current the TLV431 response requires measurement.
    lo = 1.215*(1+.1*.999/1.001)-.9e-6*10010
    hi = 1.265*(1+.1*1.001/.999)+.9e-6*10010
    ensure(1.224 < lo < hi < 1.5, 'TLV431AI clamp margin')
    for v in [11.34,12,VHI]:
        ikmin = (v-hi)/3523.52 - hi/(n*.999) - 1e-6
        ikmax = (v-lo)/3516.48 - lo/(n*1.001) + 1e-6
        print('Raw V', v, 'clamp V', lo, hi, 'estimated IK mA', ikmin*1000, ikmax*1000)
        ensure(.0001 < ikmin < ikmax < .015, 'cathode operating current')
    print('PG EN worst known V', (vmin-31631.6*.1e-6)/(1+31631.6/10989),
          'PG sink mA', VHI/31568.4*1000,
          'max PG divider V', VHI/(1+31568.4/11011))
    ensure(VHI/31568.4 < .001 and VHI/(1+31568.4/11011) < 5, 'PG pin stress')
    print('U704 ramp ms after enable, excluding startup latency',
          vmin*1.8*.95/5.7, vmax*1.8*1.05/1.4)
    print('R715 ideal upper assumptions W, J', VHI**2/4.653, .5*1.2e-6*VHI**2)


def compare(first, second, tolerances):
    for key, v in second.items():
        ensure(abs(first[key]-v) <= tolerances.get(key,.005), (key, first[key],v))
    return second


def protection(folder):
    bounds()
    for us in (.5,5,20):
        prior = compare(*(P52['edge'](folder,us,k) for k in (2,1)), {})
        new = compare(*(make(folder,us,k) for k in (2,1)), {'energy':1e-7})
        print('Edge us',us,'P52 peak A',prior,'P53 C702',new)
        ensure((prior['contact'] >= P52['HF']['FUSE_A']) == (us == .5), 'P52 contact pulse')
        ensure(new['peak'] < min(prior['contact'], VHI/4.653), 'C702 make current')
        ensure(0 < new['energy'] < .5*1.2e-6*VHI**2, 'R715 pulse energy')
    for label,kw in [('low',{}),('high',dict(voltage=vout(1))),('slow',dict(slow=True)),
                     ('inhibit',dict(hold=True)),('loss',dict(pair=.05))]:
        v = compare(*(sequence(folder,k,**kw) for k in (.5,.25)), {'dropout':1e-6})
        print('Sequencing', label, v)
        ensure(v['pre'] < 1e-4 and v['dropout'] < 1e-6, 'PG did not isolate')
        if label=='inhibit':
            ensure(v['peak'] < 1e-6 and v['rail'] < 1e-4, 'PG held low')
        else:
            ensure(v['pg'] > 1.224 and abs(v['peak']-4.41) < .01, 'delivery')
            ensure((v['rail'] >= 4.85) == (label!='loss'), 'motor voltage under load')
            ensure(v['charge'] < 4.41, 'charging load')
    for label,kw in [
        ('reference',{}), ('old_cap',dict(local=1)), ('bypass',dict(disabled=True)),
        ('nominal_cap',dict(local=4.7)), ('delay',dict(delay=5)),
        ('stiff',dict(resistance=.05)),
        ('stress',dict(resistance=.05, inductance=.01, delay=5))]:
        v = compare(*(failure(folder,k,**kw) for k in (5,2.5)),
                    {'trip':1e-8,'delay':1e-8,'current':.1,'minout':.025,'terminal':.025})
        print('Failed-high',label,kw,v,flush=True)
        ensure(v['raw'] > 9 and v['ovmax'] < 1.5, 'fault stimulus or clamp')
        ensure(abs(v['delay']-v['trip']-kw.get('delay',1.2)*1e-6) < 1e-8, 'OVLO propagation')
        ensure((v['peak'] < 6) == (label not in ('bypass','stress')), 'remote peak')
        if label in ('reference','nominal_cap','old_cap'):
            ensure((v['terminal'] < 6) == (label!='old_cap'), 'J703 peak sensitivity')
        if v['terminal'] >= 6 or v['peak'] >= 6 or v['raw'] >= 16:
            print('EXCURSION',label,'outside one or more voltage limits')


def upstream(folder):
    # C703–705 nominal aggregate at 12.66 V. Sweep the isolation delay
    # independently of the upstream clipping hypothesis.
    print('Nominal U701 input capacitor energy J', .5*21e-6*VHI**2)
    for label, opts in [('reference',{}), ('delay',dict(delay=5)),
                        ('stress',dict(delay=5, resistance=.05, inductance=.01))]:
        prior = {}
        for ns in (5,2.5):
            free = failure(folder,ns,stored=True,**opts)
            limited = failure(folder,ns,stored=True,limit_at=free['trigger']+500e-9,**opts)
            for mode,v in [('unlimited',free), ('ideal limit after fast trip',limited)]:
                if mode in prior:
                    compare(prior[mode],v,{'trigger':1e-8,'trip':1e-8,'delay':1e-8,
                                           'current':.1,'terminal':.025,'minout':.025})
                    print('Stored energy',label,mode,v)
                prior[mode] = v
            ensure(limited['current'] > free['current'], 'limiter has no effect')
            ensure(abs(limited['trigger']-free['trigger']) < 1e-8, 'trip changed before limit')
            if label=='reference':
                ensure(limited['delay'] < limited['trigger'], 'reference isolation sequence')
                ensure(max(free['peak'],limited['peak'],free['terminal'],limited['terminal']) < 6,
                       'reference output fault')
            if label=='stress':
                ensure(free['peak'] > 6 and limited['terminal'] > 6, 'stress control')


def inherited(folder):
    """Retain P52 demand cases verbatim as regression stimuli only.

    P52's simultaneous output capacitance and timed servo load do not describe
    the new two-step ramp. Check P53 charge current separately in sequence().
    """
    LIMIT, HEAD, HF, run = (P52[k] for k in ('LIMIT','HEAD','HF','run'))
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
    cases.extend(P52['protected_head_cases']())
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'p53-rails')
    base = parser.parse_args().out.expanduser().resolve()
    ensure(base.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()), 'Place output under ~/.domino')
    base.mkdir(parents=True,exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=base))
    print(folder, flush=True)
    files = [P52['POWER']/name/(name+'.kicad_sch') for name in ('Motor51','Startup51')]
    files += [Path(__file__), Path(__file__).with_name('p4-power52-rails.py')]
    def digests():
        return {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    before = digests()
    print('Sources', before)
    values,pins = P52['netlist'](folder,'Motor51')
    sv,sp = P52['netlist'](folder,'Startup51')
    values.update(sv)
    pins.update(sp)
    verify(values,pins)
    print('PASS exported Motor51 and Startup51 connectivity')
    for pin,bypass in [
        ('U803.6','U803.5'),('U804.1','U804.2'),('U702.6','U702.5'),('J701.1','J702.1'),
        ('C702.1','K701.14'),('U704.1','U704.5'),('U701.13','J702.1'),
        ('U704.2','U704.8'),('J703.2','U701.9'),('U705.2','U705.3'),('D702.2','D702.1')]:
        try:
            verify(values,{**pins,pin:pins[bypass]})
        except ValueError:
            print('Rejected injected short',pin,bypass)
        else:
            raise ValueError(pin)
    for ref,value in [('C711','1u 25V'),('C706','47u 10V'),('R715','0R')]:
        try:
            verify({**values,ref:value},pins)
        except ValueError:
            print('Rejected wrong component',ref,value)
        else:
            raise ValueError(ref)
    protection(folder)
    upstream(folder)
    inherited(folder)
    ensure(before == digests(), 'Inputs changed during checks')
    print('PASS conditional P53 protection regressions including P52 demand tests.')
    print('OPEN delayed isolation, stiff-source ringing, effective capacitance, hot losses,')
    print('PG leakage, sequencing latency, reverse conduction, SOA, clamp and actual fault waveforms.')


if __name__ == '__main__':
    main()
