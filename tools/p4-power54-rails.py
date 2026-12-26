"""P54, Motor51 conditional protection tests. Run from repository root.

P53 severe high-side short is replayed with the same 24 mOhm harness and
without crediting extra PCB resistance in the default fault stimulus. J703
is v(out), J101 is v(remote), U704 OUT is v(mid) on the unprotected side of L.
The 36 mOhm sequence budget includes another 12 mOhm of PCB copper. Check
also its placement ahead of C713/C714 and preserve 50 mOhm loss sensitivity.
C706..709 and C717..720 each retain 47 uF as a stress assumption. The
former bank alone at 47 uF and L=0.4 uH reproduces the pre-addition failure.
See TI TPSM63610 Table 7-1 and §8.2.1.2.5 for COUT guidance. Loop gain
and actual effective capacitance must still be measured at bias and temperature.
Effective C715/716 100 nF and aggregate 10 mOhm/0.4 nH are assumptions.
An illustrative 150/100 pF distributed shunt and a generic Schottky model
bound neither parasitics nor reverse recovery. The 50 A transient switch
proxy is a stress stimulus. It is not a rating. The lower L sensitivity
0.48 uH is 80% of the approximate 40 A bias plot in Vishay 34192 p.4
https://www.vishay.com/docs/34192/ihlp-4040dz-11.pdf
Beyond that point the inductance, thermal behavior and SOA require testing.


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
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import runpy
import tempfile

P53 = runpy.run_path(str(Path(__file__).with_name('p4-power53-rails.py')))
P52 = P53['P52']
ensure, compare, make = (P53[k] for k in ('ensure','compare','make'))
solve = P52['solve']
VHI = 12.66
# Constrain both FB bias directions and include full 0.1% matched-leg budgets.
def vout(sign):
    high = 68100 * (1 + .001 * sign)
    low = 16000 * (1 - .001 * sign)
    return (1 + .015 * sign) * (1 + high / low) + sign * 50e-9 * high



RAW = (706,707,708,709,717,718,719,720)


def verify(values, pins):
    """Reject missing connections and extra branches that could bypass protection."""
    def net(*terms):
        label = pins[terms[0]]
        actual = {k for k,v in pins.items() if v == label}
        ensure(set(terms) == actual, (label, actual ^ set(terms)))

    for r, v in {
        'R714':'31k6', 'R715':'4R7', 'R716':'11k', 'R717':'3k60',
        'R718':'1k01', 'R720':'10k', 'R721':'100k', 'R719':'976R', 'C710':'2n2', 'C711':'47u',
        'U705':'TLV431AIDBZR', 'D702':'PMEG4030ER', 'C712':'100n', 'U704':'TPS259814LRPWR',
    }.items():
        ensure(values[r].split()[0] == v, (r, values[r], v))
    for n in [712,713,714,716,717,718,719,720,721]:
        ensure('0.1%' in values[f'R{n}'].split(), ('tolerance',n))
    ensure('1%' in values['R715'].split(), 'R715 tolerance')
    for n in [*RAW,710,711,712]:
        ensure('25V' in values[f'C{n}'].split(), ('fault voltage',n))
    ensure(values['C711']=='47u 25V X5R','Revision D C711')
    net('R715.2','C702.1')
    net('R715.1','U702.5','K701.14','R702.2','R703.1','R705.1')
    # Neither the command pair nor the isolated LED may share the motor
    # return. An open LED prevents start. A shorted detector or missing
    # gate pull-up can defeat the independent inhibit if K701 welds.
    net('J701.2','K701.A1','D701.1','R701.2')
    net('J701.1','K701.A2','D701.2','U703.2')
    net('R701.1','U703.1')
    net('U703.4','R702.1','Q701.1')
    net('Q701.3','U702.1','R703.2','R704.2')
    net('R705.2','R706.2','U702.2')
    net('J702.2','K701.11')
    net('U702.6','U701.1','U701.18','C703.1','C704.1','C705.1','R708.2')
    for pin in ('R704.1','R706.1'):
        ensure(pins[pin] == pins['J702.1'], ('inhibit return',pin))
    for ref, expected in {
        'K701':'G2RL-1-E-DC5', 'D701':'SS34', 'U703':'TLP291','Q701':'2N7002',
        'R701':'680R','R702':'10k','R703':'75k 0.1%', 'R704':'10k 0.1%',
        'R705':'105k 0.1%','R706':'10k 0.1%',
    }.items():
        ensure(values[ref] == expected, (ref,values[ref],expected))
    net('U701.13','R714.1','R716.1','TP701.1','U704.1')
    net('R717.2','R718.1','U704.2','U705.2','R720.1')
    net('R720.2','R721.1','U705.1')
    net('R719.1','U704.9')
    net('C710.1','U704.7')
    net('U704.6','L701.1','D702.1','D703.1','C715.1','C716.1')
    net('J703.2','L701.2','D703.2','C711.1','C713.1','C714.1')
    for ref, expected in {
        'L701':'1uH IHLP4040DZEK1R0M11','D703':'PMEG4030ER',
        'C713':'220u 10V 18mR','C714':'220u 10V 18mR',
        'C715':'100n 25V','C716':'100n 25V'
    }.items():
        ensure(values[ref] == expected,(ref,values[ref]))
    for n in range(713,717):
        ensure(pins[f'C{n}.2'] == pins['J703.1'],('filter return',n))
    net('U704.5','U701.5','U701.9','U701.10','R712.1','R714.2','R717.1','C712.1',
        *(f'C{n}.1' for n in RAW))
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
                'R707':'953R','R708':'61k9','R709':'10k','U702':'TPS259470LRPWR',
                'U701':'TPSM63610RDFR'}.items():
        value(r,v)
    legs = [same('U702.5','R715.1','K701.14'),same('U702.6','U701.1','U701.18','C703.1',
              'C704.1','C705.1','R708.2'),same('U702.3','R708.1','R709.1','U701.17'),
            same('U702.9','R707.1'),same('U702.7','C701.1'),
            same('K701.11','J702.2'),same('U701.8','R712.2','R713.1'),
            same('U701.9','U701.10','R712.1','U704.5',*(f'C{n}.1' for n in RAW)),
            same('K701.A1','R701.2','D701.1','J701.2'),
            same('K701.A2','U703.2','D701.2','J701.1'),
            same('J702.1','J703.1','U702.8','U701.19','U701.20','U703.3','Q701.2',
                 'R707.2','R709.2','R713.2',*(f'C{n}.2' for n in range(701,710))),
            same('U703.4','Q701.1','R702.1'),same('Q701.3','U702.1','R703.2','R704.2')]
    for n in RAW:
        value(f'C{n}','47u')
        ensure(pins[f'C{n}.2']==gnd,('raw return',n))
    value('R712','68k1')
    value('R713','16k0')
    if len(set(legs))!=len(legs):
        raise ValueError('Motor input bypass')


def welded_contact(folder):
    """Settled state only. K701 and U703 share the command, never a return.

    Use the actual divider paths, not a second ideal switch driven by J701.
    Opto CTR, forward drop, saturation and Q701 switching are hypotheses.
    TPS25947 Rev C §6.5 sets the EN/OV bounds and pin leakage used here.
    No output discharge time, isolation leakage or J703 telemetry is implied.
    """
    for vin in (11.34,12.66):
        for case,cmd,weld,opto_short,mos_open in (
                ('open',0,False,False,False),('run',5,False,False,False),
                ('weld',0,True,False,False),('detector_short',0,True,True,False),
                ('inhibit_open',0,True,False,True)):
            # Adverse UV and OV ratios for turn-on. For stop test use the
            # opposite UV ratio and current injection into the inhibited pin.
            enable = cmd or opto_short or mos_open
            sign = 1 if enable else -1
            deck = [
                f'Vline line 0 PWL(0 0 200u {vin})',
                # Single numerical reference for the floating source (no loop).
                f'Vcommand source jn PWL(0 0 10u {cmd})',
                f'Rcommand source jp {P52["WIRE"]["command"]+P52["CONTACTS"]}','Rref jn 0 1meg',
                'Rcoil jp jn 63','R701 jp led 680','Vled led anode 0',
                'Dled anode jn ir','.model ir d(is=1e-12 n=2.2)',
                'R701w line raw .1' if weld else 'S701 line raw jp jn contact',
                '.model contact sw(ron=.1 roff=1e10 vt=2.5)',
                'R702 raw gate 10k',
                'Bopto gate 0 I=.5*max(i(Vled),0)*v(gate)/(.2+abs(v(gate)))',
                'Rfault gate 0 '+('1' if opto_short else '1T'),
                'Sgate uv 0 gate 0 inhibit',
                f'.model inhibit sw(ron={"1e10" if mos_open else "10"} roff=1e10 vt=2)',
                f'R703 raw uv {75000*(1+sign*.001)}',f'R704 uv 0 {10000*(1-sign*.001)}',
                f'Iuv uv 0 {sign*100}n','R705 raw ov 104895','R706 ov 0 10010',
                'Iov 0 ov 100n','R715 raw cap 4.7','C702 cap 0 1u',
                '.tran 1u 500u']
            m = solve(folder,f'inhibit_{vin}_{case}',deck,
                      {n:f'find v({n}) at=490u' for n in ('raw','gate','uv','ov')})
            print('K701 settled',vin,case,m)
            ensure(abs(m['raw']-(vin if weld or cmd else 0)) < .01, (case,m))
            ensure(m['ov'] < 1.183, ('OV rising',case,m))
            if enable:
                ensure(m['uv'] > 1.223, ('missed enable or double fault',case,m))
            else:
                ensure(m['uv'] < .45, ('failed shutdown',case,m))
            if case=='weld':
                ensure(m['gate'] > 10, ('Q701 not driven',m))
    # TPS259470L falling OV threshold may be only 1.076 V. Check recovery
    # separately from rising lockout. This does not assert automatic retry.
    recovery = 1.076*(1+104895/10010) - 100e-9*104895
    print('U702 worst-case OV reset requires input below', recovery, 'V')
    print('PASS conditional K701 welded input live with U702 EN low. Both double faults raise EN.')
    print('OPEN J703 discharge, actual output supervision and OV recovery at high line.')


def output(l,c,esr,dcr,esl,local):
    # Incremental L lower bound includes saturation. ESR/ESL are the effective
    # aggregate of two matched polymer branches in parallel. C711 is separate.
    return ['.options method=gear reltol=1e-5',f'L701 mid winding {l}u', f'Rwinding winding out {dcr}m',
            f'Cbulk dielectric 0 {c}u',f'Rbulk dielectric foil {esr}m',
            f'Lbulk foil out {esl}n',f'C711 ceramic 0 {local}u',
            'Rcer ceramic via 5m','Lcer via out .6n',
            'Cmid mid 0 150p','Cpar out 0 100p','Lsw mid bypass .4n','Rsw bypass cpad 10m','Csw cpad 0 100n','D702 0 mid schottky','Vfree out diode 0','D703 diode mid schottky',
            '.model schottky d(is=1u rs=.025)', 'Bwatts watts 0 V=v(out,mid)*i(vfree)']


def sequence(folder, step, hold=False, slow=False, pair=.036, voltage=None, l=1.2, c=528, esr=9, dcr=3.5, slope=4, copper=0, raw_cap=451.2, local=56.4, amps=4.41):
    # Conditional linear output ramp. PG held low using the specified maximum
    # sink resistance, released after the raw supply settles, then pulled low
    # again. This tests the electrical interlock, not a communications inhibit.
    raw = vout(-1) if voltage is None else voltage
    ss = (2.7 if slow else 1.6) / .9
    release = ss + (3.75 if slow else 1.2)
    rate = 1.4/(2.2*1.05) if slow else 5.7/(2.2*.95)
    start = release + raw/rate + .5
    stop = start + 2
    deck = [
        f'Vbuck supply 0 PWL(0 0 {ss}m {raw})',
        # U701 linear ramp with explicit output bank at +20% and C712.
        f'Craw motor 0 {raw_cap}u', 'C712 motor 0 .12u',
        f'Rslope supply motor {slope}m','R714 motor pg 31631.6', 'R716 pg 0 10989', 'Ileak pg 0 100n',
        'Vreset reset 0 1' if hold else
        f'Vreset reset 0 PWL(0 1 {release}m 1 {release+.001}m 0 {stop}m 0 {stop+.001}m 1)',
        'Sreset pg 0 reset 0 od', '.model od sw(ron=125 roff=1e10 vt=.5)',
        # Internal slew control proxy. Prevent active reverse discharge of the
        # load capacitor from the ideal ramp source after PG drops.
        f'Bdv motor gate V=max(0,v(motor)-max(0,(time-{release}m)*{rate*1000}))',
        'Vsense gate s 0', 'Vlogic on 0 1','Sgate on enable pg 0 pass','Ren enable 0 10k',
        'Cfall state 0 1n','Rfall state 0 1g',
        'Bfall 0 state I=(v(enable)<.5)?max(0,min(5m,(1-v(state)))):-min(5m,v(state))',
        'Bgate s mid I=(v(state)>.999999)?0:min(v(s,mid)/.0084,50*(1-v(state)))',
        '.model pass sw(ron=.0084 roff=1e10 vt=1.17 vh=.054)',
        *output(l,c,esr,dcr+copper,1,local), *P52['motor_pair'](pair), 'Lpair lead remote 500n',
        'Resr remote cap 60m', 'C101 cap 0 564u', 'C102 remote 0 12.12u',
        'Brev rev 0 V=v(mid,motor)',
        # Idle is an assumption. Full demand starts only after OUT5 settles.
        f'Bservo remote 0 I=min(1,v(remote)/1)*(.15+{amps-.15}*{P52["ramp"](start,.1)})',
        f'.tran {step}u {stop+1}m 0 {step}u']
    return solve(folder, f'seq_{amps}_{local}_{raw_cap}_{copper}_{l}_{c}_{esr}_{dcr}_{slope}_{raw}_{pair}_{hold}_{slow}_{step}', deck, {
        'buck_make':f'min i(vbuck) to={release}m','buck_load':'min i(vbuck)',
        'raw_overshoot':'max v(motor)','pg':'max v(pg)', 'pre':'max v(remote) to='+str(release)+'m',
        'peak':'max i(vsense)', 'dropout':f'max i(vsense) from={stop+.02}m',
        'charge':f'max i(vsense) to={start}m',
        'rail':f'min v(remote) from={start}m to={stop-.1}m',
        'minout':'min v(mid)','reverse':'max v(rev)','dc':f'find v(remote) at={stop-.1}m',
        'residual':f'find v(remote) at={stop+.01}m'})


def failure(folder, ns, delay=1.2, resistance=.255, disabled=False, inductance=2.2, local=6,
            stored=False, limit_at=None, l=.48, c=352, esr=9,
            dcr=1, esl=2, load=0, release=5, raw_cap=47, ron=6, added=47, fall=200):
    """U701 high-side short while already enabled,  PG stuck high.

    A matched line delays OVLO sensing. The switch current ceiling falls
    from 50 A to zero over 200 ns after that delay, without crediting fast trip.
    TI tOVLO is typical to *start* of fall. Sweep longer delays and lower
    source impedance. Credit upstream clipping only in the paired sensitivity.
    U705 is a static clamp proxy above the detector threshold.
    """
    # Compensate the initial fault-path IR drop with the loaded pre-fault
    # regulator. Leave the full short impedance in place after the 50 ns edge.
    hi = vout(1) + load*resistance
    metrics = {}
    if stored:
        # Sensitivity with precharged U701 input caps and optional U702 trip.
        # 25 mOhm of total fault path assigned to the failed high-side switch.
        # Credit only in this scenario: 500 ns typical to onset of current
        # reduction at 3x ILIM, then instant ideal clipping. Real settling may
        # take much longer. Threshold timing comes from the paired unclipped run.
        imax = P52['P51']['bounds'](953)[1]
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
        f'Lbuck sw raw {inductance}u', f'Craw raw 0 {raw_cap}u',
        'R717 raw ov 3603.60', 'R718 ov 0 1008.99', 'Ileak ov 0 .1u',
        'R720 ov ref 9990', 'R721 ref 0 99900', 'Iref ref 0 .9u',
        'Bshunt ov 0 I=max(0,(v(ov)-1.405)/2)',
        'Ebuf buf 0 ov 0 1', f'Tsense buf 0 delayed 0 z0=1k td={delay}u', 'Rterm delayed 0 1k',
        'Rshort raw mid .006' if disabled else '* healthy isolation',
        # Fall in switch current capability begins after threshold + delay.
        # A finite slope avoids an infinite voltage impulse driving capacitor ESL.
        'Cfall state 0 1n', 'Rfall state 0 1g',
        f'Bfall 0 state I=(v(delayed)>1.224)?{1000/fall}m:0',
        f'Bpass raw mid I=(v(state)>1)?0:min(v(raw,mid)/{ron}m,50*(1-v(state)))',
        *output(l,c,esr,dcr,esl,local), *P52['motor_pair'](.024), 'Lpair lead remote 500n',
        'Resr remote cap 60m', 'C101 cap 0 376u', 'C102 remote 0 8.08u',
        'Brev rev 0 V=v(mid,raw)',
        f'Iservo remote 0 PWL(0 {load} {release}u {load} {release+.01}u 0)',
        f'.tran {ns}n 125u 0 {ns}n']
    # Two separate banks. Preserve 47 uF weak C706..709 stimulus and include
    # C717..720 at the same 25% retention with additional ESL and ESR.
    if added:
        deck.extend(['Ladded raw branch 1n','Radded branch extra 5m',f'Cadded extra 0 {added}u'])
    if disabled:
        deck = [line for line in deck if not line.startswith('Bpass')]
    return solve(folder, f'fault_{added}_{fall}_{l}_{c}_{esr}_{esl}_{dcr}_{load}_{release}_{raw_cap}_{ron}_{ns}_{delay}_{resistance}_{disabled}_{inductance}_{local}_{stored}_{limit_at}', deck, {
        **metrics,
        'raw':'max v(raw)', 'peak':'max v(remote)', 'terminal':'max v(out)',
        'trip':'when v(ov)=1.224 rise=1', 'delay':'when v(delayed)=1.224 rise=1',
        'current':'min i(vfault)', 'ovmax':'max v(ov)', 'minout':'min v(mid)',
        'coil':'max i(l701)', 'free':'max i(vfree)', 'joules':'integ v(watts)',
        'reversal':'max v(rev)', 'cut':'max v(mid)'})


def bounds():
    # TLV431AI limits. Model off-state + 0.9 uA reference bias as sensitivity.
    # Effective 1.01k || (10k+100k). Bound both directions of bias and leakage.
    vmin, vmax = vout(-1), vout(1)
    n = 1 / (1/1010 + 1/110000)
    vlo = 1.176*(1+3600*.999/(n*1.001)) - 1.1e-6*3600*.999
    vhi = 1.224*(1+3600*1.001/(n*.999)) + 1.1e-6*3600*1.001
    reset = 1.116*(1+3600*1.001/(n*.999)) + 1.1e-6*3600*1.001
    print('Raw V bounds', vmin, vmax, 'OVLO rising V', vlo, vhi, 'max falling V', reset)
    ensure(vmax < vlo < vhi < 6, 'OVLO window')
    # Below minimum clamp current the TLV431 response requires measurement.
    lo = 1.215*(1+.1*.999/1.001)-.9e-6*10010
    hi = 1.265*(1+.1*1.001/.999)+.9e-6*10010
    ensure(1.224 < lo < hi < 1.5, 'TLV431AI clamp margin')
    for v in [11.34,12,VHI]:
        ikmin = (v-hi)/3603.60 - hi/(n*.999) - 1e-6
        ikmax = (v-lo)/3596.4 - lo/(n*1.001) + 1e-6
        print('Raw V', v, 'clamp V', lo, hi, 'estimated IK mA', ikmin*1000, ikmax*1000)
        ensure(.0001 < ikmin < ikmax < .015, 'cathode operating current')
    print('PG EN worst known V', (vmin-31631.6*.1e-6)/(1+31631.6/10989),
          'PG sink mA', VHI/31568.4*1000,
          'max PG divider V', VHI/(1+31568.4/11011))
    ensure(VHI/31568.4 < .001 and VHI/(1+31568.4/11011) < 5, 'PG pin stress')
    print('U704 ramp ms after enable, excluding startup latency',
          vmin*2.2*.95/5.7, vmax*2.2*1.05/1.4)
    print('R715 ideal upper assumptions W, J', VHI**2/4.653, .5*1.2e-6*VHI**2)


def overload(folder):
    # Hold the entire 5.22 A load on independent fused pairs at the loaded inlet.
    # Use upper output voltage for input watts and lower for remote drop.
    spec = P52['PANEL_SPEC']
    # TI TPS25947 eq.5 and TPS25981 eq.13. +/-10% and
    # +/-0.1% are screening assumptions, not guaranteed trip limits.
    ensure(P52['P51']['ILM']['m']==953,'U702 branch mismatch')
    threshold = P52['P51']['bounds'](953)
    output_limits = (6585*.90/(976*1.001),6585*1.10/(976*.999))
    print('Conditional input/output limits A', threshold, output_limits)
    ensure(threshold[1] < 4 and output_limits[1] < 8, 'current-limit envelope')
    for branch, fault in [('fm',dict(fm_pair=.080)),('ft',dict(torso=.090))]:
        try:
            P52['run'](folder,'insufficient_'+branch,2,split=True,**fault)
        except ValueError as error:
            ensure(error.args[0][:2]==('branch allocation exceeded',branch),error)
            print('Rejected insufficient wire budget',error)
        else:
            raise ValueError(('insufficient wire budget accepted',branch))
    for case,vin,load,split,common,expected in [
            ('screened',spec['SOURCE'],5.22,True,0,set()),
            ('installed',spec['UHP_LOW'],5.22,True,spec['TRUNK_MOHM']/1000,set()),
            ('previous_floor',12.,5.22,True,.015,set()),
            ('untrimmed',11.70,5.22,True,.015,{'h','uv'}),
            ('high_line',12.66,5.22,True,0,set()),
            ('low_input',11.34,5.22,True,0,{'h','m','uv'}),
            ('shared',11.85,5.35,False,0,{'ft'}),
            ('separate',11.85,5.35,True,0,set()),
            ('lead_loss',11.85,5.22,True,.015,{'h'})]:
        results=[]
        for step in (2,1):
            v,errors=P52['run'](folder,'overload_'+case,step,vin=vin,
                pair=spec['WIRE_TARGET'],servo=load,motor_v=vout(1),
                split=split,inlet_pair=common)
            results.append(v)
            ensure(set(errors)==expected,(case,errors,expected))
            # TI TPS25947 Rev C p9: Kmin at 750 and 1650 ohms.
            # Additional sensitivity, not a guaranteed interpolated threshold.
            guarded_h = 2970/(P52['P51']['ILM']['h']*1.001)
            guarded_m = 2970/(P52['P51']['ILM']['m']*1.001)
            if case in ('installed','screened','previous_floor','high_line'):
                print('TI sensitivity',case,'head and motor reserve A',guarded_h-v['h'],guarded_m-v['m'],flush=True)
                ensure((v['h'] < guarded_h) == (case!='previous_floor') and v['m'] < guarded_m,(case,v))
            if case=='previous_floor':
                try:
                    spec['check_j3_source'](vin,VHI,common*1000,v['total'])
                except ValueError as exc:
                    ensure('excess common loss' in str(exc),exc)
                    print('Legacy 15 mOhm feed rejected at split',v['split_v'])
                else:
                    raise ValueError('stock 12 V source incorrectly accepted')
            if case=='installed':
                floor = spec['check_j3_source'](vin,VHI,common*1000,v['total'])
                # ngspice meas prints 6 significant digits. Allow one half
                # last digit in voltage and current in the KVL cross-check.
                ensure(abs(v['split_v'] - floor) <= 50e-6 + 5e-6*common and v['split_v'] >= spec['SOURCE'],v)
                print('Simultaneous 5.22 A, voltage and input current reserves',
                      v['split_v']-spec['SOURCE'], v['min_hout']-spec['FLOOR'],
                      P52['LIMIT']['h']-v['h'], threshold[0]-v['m'], flush=True)
            if case=='screened':
                ensure(v['m']>P52['P51']['bounds'](1020)[0], 'old R707 control missed')
        compare(*results,{'mid_time':2e-6,'gate_time':2e-6})
    old_low = .985*(1+71500*.999/(16900*1.001))-50e-9*71500*.999
    former = sequence(folder,.1,amps=5.22,voltage=old_low,pair=.024,copper=12,c=352,esr=3)
    print('Previous divider 5.22 A minimum',former['rail'],flush=True)
    ensure(abs(former['rail']-4.85805)<.0001,former)
    for name,kw in [('nominal',{}),('min_c',dict(c=352,esr=3)),
                    ('heavy_copper',dict(copper=10,c=352,esr=3)),
                    ('light_copper',dict(copper=18.31,c=352,esr=3)),
                    ('copper_stress',dict(copper=20,c=352,esr=3)),
                    ('cold',dict(dcr=1,slope=.01,esr=3)),
                    ('slow',dict(slow=True)),('high',dict(voltage=vout(1))),
                    ('loss_control',dict(copper=21))]:
        opts={'pair':.024,'copper':12,**kw}
        v=compare(*(sequence(folder,s,amps=5.22,**opts) for s in (.2,.1)),{'dropout':1e-6})
        print('5.22 A',name,v['rail'],v['peak'],v['charge'],flush=True)
        ensure((v['rail']>=4.85)==(name!='loss_control'),(name,v))
        ensure(v['peak']<output_limits[0] and -v['buck_load']<8 and v['charge']<4.41,(name,v))
        ensure(v['pre']<1e-4 and v['dropout']<1e-6 and v['raw_overshoot']<5.39,(name,v))
        if name=='min_c':
            ensure(v['rail']-former['rail']>.020,('lost divider margin',v))
        if name=='cold':
            ensure(v['peak']>5.43,'old R719 sensitivity missed')


def protection(folder):
    bounds()
    for us in (.5,5,20):
        prior = compare(*(P52['edge'](folder,us,k) for k in (2,1)), {})
        new = compare(*(make(folder,us,k) for k in (2,1)), {'energy':1e-7})
        print('Edge us',us,'P52 peak A',prior,'P53 C702',new)
        ensure((prior['contact'] >= P52['HF']['FUSE_A']) == (us == .5), 'P52 contact pulse')
        ensure(new['peak'] < min(prior['contact'], VHI/4.653), 'C702 make current')
        ensure(0 < new['energy'] < .5*1.2e-6*VHI**2, 'R715 pulse energy')

    peak = 0
    for label,kw in [('low',{}),('high',dict(voltage=vout(1))),('slow',dict(slow=True)),
                     ('inhibit',dict(hold=True)),('legacy_loss',dict(pair=.05,voltage=.985*(1+71500*.999/(16900*1.001))-50e-9*71500*.999)),
                     ('recovered',dict(pair=.05)),('loss',dict(pair=.060)),
                     ('biased',dict(local=6)),('light_filter',dict(l=.56,c=352,esr=3)),('min_c',dict(c=352,esr=3)),
                     ('board',dict(pair=.024,copper=12)),
                     ('routed',dict(pair=.024,copper=9.3,voltage=vout(1))),
                     ('raw_min',dict(raw_cap=94)),
                     ('board_low_c',dict(pair=.024,copper=12,c=352,esr=3)),
                     ('cold',dict(dcr=1,slope=.01,esr=3))]:
        v = compare(*(sequence(folder,k,**kw) for k in (.2,.1)), {'dropout':1e-6})
        print('Sequencing',label,v,flush=True)
        ensure(-1.36 < v['buck_make'] < 0 and -8 < v['buck_load'] <= 0,'U701 charge/load')
        ensure(v['raw_overshoot']<5.39,'OVLO headroom')
        ensure(v['pre'] < 1e-4 and v['dropout'] < 1e-6,'PG did not isolate')
        ensure(v['minout'] > -.3 and v['reverse'] < .3,'U704 sequence limits')
        if label=='inhibit':
            ensure(v['peak'] < 1e-6 and v['rail'] < 1e-4,'PG held low')
        else:
            ensure(v['pg'] > 1.224 and abs(v['dc']-(kw.get('voltage',vout(-1))-4.41*(
                kw.get('pair',.036)+.0084+kw.get('dcr',3.5)*.001+(kw.get('slope',4)+kw.get('copper',0))*.001))) < .002,'delivery')
            ensure((v['rail'] >= 4.85) == (label not in ('legacy_loss','loss')),'motor voltage under load')
            ensure(v['charge'] < 4.41,'charging load')
            # Screen against the ~1.1k row in TI §6.5, not a guaranteed
            # current limit at R719, temperature and transient conditions.
            ensure(v['peak'] < 5.43,'U704 current screening threshold')
            peak = max(peak,-v['buck_load'])

    # Apply P54's high rail to charging and steady-state load. Retain the
    # old shared branch as an unscreened negative control.
    # Holding a step peak indefinitely is an overload sensitivity only.
    # Replay historical reference and test installed wiring at both sources.
    panel = P52['PANEL_SPEC']
    screened = dict(vin=panel['SOURCE'],pair=panel['WIRE_TARGET'],split=True)
    for name,amps,options in [('legacy_rated_P54',4.41,dict(installed=False)),
                              ('legacy_held_peak_P54',peak,dict(installed=False)),
                              ('legacy_shared_unscreened_P54',4.41,dict(vin=panel['UNSCREENED'],pair=panel['WIRE_TARGET'])),
                              ('unscreened_P54',4.41,dict(screened,vin=panel['UNSCREENED'])),
                              ('rated_P54',4.41,screened),('held_peak_P54',peak,screened)]:
        previous = None
        for step in (2,1):
            result,issues = P52['run'](folder,name,step,servo=amps,motor_v=vout(1),**options)
            if name == 'unscreened_P54':
                ensure({'h','uv'}.issubset(issues), ('unscreened head fault escaped',issues))
            elif name == 'legacy_shared_unscreened_P54':
                ensure({'audio_guard','h','uv'}.issubset(issues) and result['min_j414']<10.8,
                       ('unscreened P54 fault escaped',issues))
            elif name.endswith('rated_P54'):
                ensure(not issues,('rated P54 demand',issues))
            else:
                print('Sensitivity only. Holding the transient indefinitely',amps,issues)
            if previous is not None:
                compare(previous,result,{'mid_time':2e-6,'gate_time':2e-6})
            previous = result


STRESS = dict(delay=5, resistance=.05, inductance=.01)
TOL = {'trip':1e-8,'delay':1e-8,'trigger':1e-8,'current':.1,'minout':.025,
       'terminal':.025,'joules':1e-6,'coil':.05,'free':.05,'cut':.025}


def faults(folder):
    protected = []
    # Reproduce the two revision C counterexamples before testing D.
    # Separate folders avoid aliasing runs that differ only by a parasitic.
    cases_to_run=[]
    for cap,esl,fall in [(1,2,100),(2.2,4,200)]:
        cases_to_run.append((f'C_control_{fall}',dict(stored=True,l=.4,esr=3,
                             fall=fall,local=cap,esl=esl,**STRESS)))
    for cap in (6,8,13,56.4):
        for esl in (2,4):
            for fall in (100,200,500):
                cases_to_run.append((f'D_{cap}_{esl}_{fall}',dict(stored=True,l=.4,
                                     esr=3,fall=fall,local=cap,esl=esl,**STRESS)))
    cases_to_run.extend([('P53',dict(stored=True,**STRESS)),('reference',{}),
                     ('old_cap',dict(local=1)),('bypass',dict(disabled=True)),
                     ('nominal_cap',dict(local=47)),('delay',dict(delay=5)),
                     ('stiff',dict(resistance=.05)),('stress',STRESS),
                     ('stored',dict(stored=True)),('slow_store',dict(stored=True,delay=5)),
                     ('severe',dict(stored=True,**STRESS)),
                     ('release',dict(stored=True,load=4.41,**STRESS)),
                     ('release_at_cut',dict(stored=True,load=4.41,release=10.35,**STRESS)),
                     ('full',dict(stored=True,load=4.41,release=126,**STRESS)),
                     ('hot',dict(esr=12.5,dcr=3.5,ron=8.4,stored=True,**STRESS)),
                     ('low_R',dict(esr=3,ron=3,stored=True,**STRESS)),
                     ('nominal',dict(l=1,c=440,esl=1,stored=True,**STRESS)),
                     ('high_L',dict(l=1.2,c=528,esl=1,stored=True,**STRESS)),
                     ('original_raw',dict(raw_cap=94,added=0,stored=True,**STRESS)),
                     ('lost_raw',dict(l=.4,local=2.2,raw_cap=47,added=0,stored=True,**STRESS)),
                     ('deep_sat',dict(l=.4,raw_cap=47,stored=True,**STRESS)),
                     ('deep_release',dict(l=.4,load=4.41,stored=True,**STRESS)),
                     ('deep_low_esr',dict(l=.4,esr=3,stored=True,**STRESS)),
                     ('slow_cut',dict(l=.4,fall=500,stored=True,**STRESS)),
                     ('fast_cut',dict(l=.4,fall=100,stored=True,**STRESS)),
                     ('high_raw',dict(raw_cap=225.6,added=225.6,stored=True,**STRESS)),

                     ('extra_copper',dict(dcr=15.5,stored=True,**STRESS)),
                     ('lost_bulk',dict(local=2.2,c=176,esr=18,esl=4,stored=True,**STRESS))])
    from concurrent.futures import ThreadPoolExecutor
    def evaluate(case):
        label,kw=case
        path=folder/label
        path.mkdir()
        return run_fault(path,label,kw)
    with ThreadPoolExecutor(max_workers=4) as pool:
        reports=list(pool.map(evaluate,cases_to_run))
        for rows,lines in reports:
            print(*lines,sep="\n")
            protected.extend(rows)
    ensure(len(protected)==180,'incomplete protection matrix')
    print('Protected cases',len(protected)//2,'(each at two timestep ceilings)')
    for key in ('terminal','peak','coil','free','cut','joules'):
        print('Worst',key,max((v[key],label,mode) for label,mode,v in protected))



def run_fault(folder,label,kw):
    protected=[]
    lines=[]
    fn = P53['failure'] if label=='P53' else failure
    free = [fn(folder,k,**kw) for k in (5,2.5)]
    compare(*free,TOL)
    cases = [('unlimited',free)]
    if kw.get('stored'):
        limited = [fn(folder,k,limit_at=free[1]['trigger']+500e-9,**kw) for k in (5,2.5)]
        compare(*limited,TOL)
        cases.append(('clipped',limited))
        for before,after in zip(free,limited):
            ensure(after['current'] > before['current'],'limiter has no effect')
            ensure(abs(after['trigger']-before['trigger']) < 1e-8,'trip changed before limit')
    for mode,results in cases:
        for ns,v in zip((5,2.5),results):
            lines.append(f'Failed-high {label} {mode} {ns} ns {v}')
            ensure(v['ovmax'] < 1.5 and v['raw'] > 5.5,'fault stimulus or clamp')
            ensure(abs(v['delay']-v['trip']-kw.get('delay',1.2)*1e-6) < 1e-8,'OVLO propagation')
            if label.startswith('C_control_') or label in ('P53','bypass','lost_bulk','lost_raw'):
                if mode=='unlimited':
                    ensure(v['terminal'] >= 6,'failed negative control')
                continue
            ensure(max(v['terminal'],v['peak']) < 6,'protected endpoint')
            ensure(v['minout'] > -.3 and v['reversal'] < .3,'U704 output limits')
            protected.append((label,f'{mode} {ns} ns',v))
    return protected,lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'p54-rails')
    base = parser.parse_args().out.expanduser().resolve()
    ensure(base.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()), 'Place output under ~/.domino')
    base.mkdir(parents=True,exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=base))
    print(folder, flush=True)
    files = [P52['POWER']/name/(name+'.kicad_sch') for name in ('Motor51','Startup51')]
    files += [f.with_suffix('.kicad_pcb') for f in files]
    files.extend([P52['POWER']/'Panel51/check.py',P52['POWER']/'HeadFeed/check_feed.py',P52['MODEL'],P52['POWER']/'Startup51/branches.csv',Path(__file__).with_name('p4_weld.py')])
    files += [P52["POWER"]/"Startup51/qualify.py",Path(__file__),Path(__file__).with_name('p4-power53-rails.py'), Path(__file__).with_name('p4-power52-rails.py')]
    files += [P52['POWER']/'Panel51/check.py', Path(__file__).with_name('p4-option-power.py')]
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
        ('U703.1','J701.2'),('J701.1','J702.1'),('Q701.1','Q701.2'),
        ('R704.1','R703.1'),('R706.1','R705.1'),('U702.1','U702.2'),
        ('U803.6','U803.5'),('U804.1','U804.2'),('U702.6','U702.5'),('J701.1','J702.1'),
        ('C702.1','K701.14'),('U704.1','U704.5'),('U701.13','J702.1'),
        ('U704.2','U704.8'),('J703.2','U701.9'),('U705.2','U705.3'),('D702.2','D702.1'),('L701.1','L701.2'),('D703.2','J703.1'),('C713.2','C713.1'),('C716.1','C714.1')]:
        try:
            verify(values,{**pins,pin:pins[bypass]})
        except ValueError:
            print('Rejected injected short',pin,bypass)
        else:
            raise ValueError(pin)
    for ref,value in [('R702','100k'),('R701','680k'),('R703','7k5 0.1%'),
                      ('R707','1k02 0.1%'),('R719','1k10 0.1%'),('R712','100k 0.1%'),('R713','23k7 0.1%'),('C710','1n8 C0G 25V'),('C711','1u 25V'),('C706','47u 10V'),('R715','0R'),('L701','0R'),('C713','47u'),('R713','24k3'),('R717','3k52'),('C715','10n 25V'),('C720','47u 10V')]:
        try:
            verify({**values,ref:value},pins)
        except ValueError:
            print('Rejected wrong component',ref,value)
        else:
            raise ValueError(ref)
    welded_contact(folder)
    overload(folder)
    runpy.run_path(str(Path(__file__).with_name('p4_weld.py')))['run'](folder)
    # Each deck family owns its own files. Check every producer result.
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(fn,folder) for fn in (protection,faults,P53['inherited'])]
        for job in jobs:
            job.result()
    ensure(before == digests(), 'Inputs changed during checks')
    print('PASS conditional P54 protection regressions including P52 demand tests.')
    print('OPEN actual isolation delay, PVT parasitics, effective capacitance, hot losses,')
    print('PG leakage, sequencing latency, reverse conduction, SOA, clamp and actual fault waveforms.')


if __name__ == '__main__':
    main()
