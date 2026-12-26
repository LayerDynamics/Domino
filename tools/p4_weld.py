"""Motor51 K701 welded closed during a RUN to STOP transition.

Run with python3 -B tools/p4_weld.py. Requires KiCad CLI and ngspice.
The exported P54 circuit, rather than the old direct-drive stack, is checked
before solving. All trials start at a powered DC operating point. A weld
keeps J702.2 connected to U702 IN throughout. Never use J701 as a proxy
for J703 voltage. Source isolation and retained output charge are separate.

TPS25947 Rev C §§6.5, 7.3 AUXOFF and UVLO, TPSM63610 §7.4.1:
https://www.ti.com/lit/ds/symlink/tps25947.pdf
https://www.ti.com/lit/ds/symlink/tpsm63610.pdf
Switch and PG delays, leakage, effective capacitance, CTR and coil L are
sensitivity inputs. This model cannot bound contact release, reverse paths,
external power injection, actuator coasting, thermal limits or safe stop time.
"""
from math import exp
import os
from pathlib import Path
import runpy
import tempfile


def _case(p54, folder, vin, fault, step):
    p52 = p54['P52']
    # Resistive dummy loads at J101. A nearly open load must expose retained
    # charge. No invented discharge resistor on the protected output.
    # TI TPS25981 Rev D §7.3.8 and Fig 6-25. Typical only. Retain the
    # missing-QOD control for thermal shutdown / unpowered pulldown.
    # ROBOTIS XL330-M288-T lists 17 mA standby. Three axes at 5 V
    # approximated as resistors, not a measured brownout characteristic.
    # https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/
    load = {'idle': 35, 'open': 1e7, 'no_qod': 1e7, 'standby': 5/.051,
            'standby_no_qod': 5/.051}.get(fault, 1.2)
    qod = not fault.endswith('no_qod')
    deck = [
        f'Vsupply line 0 {vin}', 'R701w line raw .1',
        'R715 raw cap 4.7', 'C702 cap 0 1u',
        # Isolated command, upstream contact opens at 1 ms. Include K701
        # flyback diode and a hypothetical 100 mH coil, no shared return.
        'Vcmd logic 0 PWL(0 5 1m 5 1.001m 0)', 'V5 src jn 5', 'Bcmd cmd 0 V=v(jp,jn)',
        'Scommand src wire logic 0 relay', '.model relay sw(ron=.1 roff=1e10 vt=2.5)',
        f'Rwirecmd wire jp {p52["WIRE"]["command"]+p52["CONTACTS"]}',
        'Rref jn 0 1meg', 'Rcoil jp coil 63', 'Lcoil coil jn 100m',
        'D701 jn jp schottky', 'R701 jp led 680', 'Vled led anode 0',
        'Dled anode jn ir', '.model ir d(is=1e-12 n=2.2)',
        # P54 optical transfer hypothesis, 20 us storage proxy, 10 uA
        # dark sink and gate capacitance. A detector short defeats inhibit.
        'Bphoto current 0 V=.5*max(i(Vled),0)', 'Rstore current ctr 1k',
        'Cstore ctr 0 20n', 'Bopto gate 0 I=(v(ctr)+10u)*v(gate)/(.2+abs(v(gate)))',
        'R702 raw gate 10100', 'Cgate gate 0 100p',
        'Rfault gate 0 '+('1' if fault == 'opto_short' else '1T'),
        'Sgate uv 0 gate 0 inhibit',
        f'.model inhibit sw(ron={"1e10" if fault=="mos_open" else "10"} roff=1e10 vt=2)',
        'R703 raw uv 74925', 'R704 uv 0 10010', 'Iuv 0 uv 100n',
        # EN falling at 1.076 V. Explicit RC command lag, 20 uA input
        # leakage stress, no credit for an intrinsic output discharge.
        'Bpermit permit 0 V=(v(uv)>1.076)?1:0', 'Rdelay permit en 1k',
        'Cdelay en 0 10n', 'Vpath raw path 0', 'S702 path buck en 0 efuse',
        '.model efuse sw(ron=.05 roff=1e12 vt=.5 vh=.01)',
        'Rbridge path buck '+('.01' if fault == 'efuse_short' else '1T'),
        'Bleak path buck I=20u*min(1,max(0,v(path,buck)))',
        'Cin buck 0 25.2u', 'R708 buck aux 61900', 'R709 aux 0 10k',
        'Saux aux 0 0 permit sink', '.model sink sw(ron=125 roff=1e10 vt=-.5)',
        # U701 averaged one-way buck, 85% efficiency. No ideal voltage
        # source clamps the output to zero on loss of enable.
        f'Vset set 0 {p54["vout"](1)}', 'Vsense set reg 0',
        'Breg reg motor I=(v(aux)>1.2)?max(0,v(reg,motor)/.004):0',
        'Bdraw buck 0 I=i(Vsense)*v(motor)/(.85*max(1,v(buck)))',
        'Craw motor 0 451.32u', 'Rfb motor 0 84100', 'Rov motor 0 4610',
        'R714 motor pg 31631.6', 'R716 pg 0 10989',
        'Breset reset 0 V=(v(aux)>1.2 && v(motor)>4.8)?1:0',
        'Spg pg 0 0 reset sink',
        # 200 ns RC gate proxy. Avoid an instantaneous current
        # discontinuity at the mid-node shunt and inductor.
        'Vlogic on 0 1', 'Sgate704 on enable pg 0 pass','Ren enable 0 10k',
        'Bdriver drive 0 V=v(enable)', 'Cfall state 0 1n','Rfall drive state 200',
        'B704 motor mid I=max(0,v(state))*v(motor,mid)/.0084',
        '.model pass sw(ron=.0084 roff=1e10 vt=1.17 vh=.054)',
        # U704 OUT is upstream of L701. Do not credit QOD below 2.7 V IN.
        'Bqod mid 0 I=(v(pg)<1.073 && v(motor)>=2.7)?v(mid)/490:0'
        if qod else 'Rqod_disabled mid 0 1T',
        *p54['output'](1.2, 528, 9, 3.5, 1, 56.4),
        *p52['motor_pair'](.036), 'Lpair lead remote 500n',
        'Resr remote cap101 60m', 'C101 cap101 0 564u', 'C102 remote 0 12.12u',
        # Seed only the RUN input and output-switch state during the DC
        # solve. Both freely settle for .9 ms before the RUN measurement.
        f'.ic v(buck)={vin} v(state)=1',
        f'Rload remote 0 {load}', f'.tran {step}u 51m 0 {step}u',
    ]
    metrics = {
        'running': 'find v(remote) at=.9m', 'command': 'find v(cmd) at=50m',
        'raw_min': 'min v(raw) from=2m', 'uv_max': 'max v(uv) from=2m',
        'feed_max': 'max i(Vpath) from=2m', 'aux_max': 'max v(aux) from=2m',
        'peak': 'max v(out)', 'early': 'find v(out) at=1.1m',
        'j703': 'find v(out) at=50m', 'j101': 'find v(remote) at=50m',
    }
    return p54['solve'](folder, f'weld_{vin}_{fault}_{step}', deck, metrics)


def run(folder):
    """Check the welded path and double faults in a private subdirectory."""
    p54 = runpy.run_path(str(Path(__file__).with_name('p4-power54-rails.py')))
    ensure = p54['ensure']
    work = Path(tempfile.mkdtemp(prefix='weld-', dir=folder))
    print('Weld transient evidence', work, flush=True)
    values, pins = p54['P52']['netlist'](work, 'Motor51')
    sv, sp = p54['P52']['netlist'](work, 'Startup51')
    p54['verify']({**values, **sv}, {**pins, **sp})
    for vin in (11.34, 12.66):
        history = {}
        for fault in ('loaded', 'idle', 'no_qod', 'open', 'standby_no_qod', 'standby', 'opto_short', 'mos_open', 'efuse_short'):
            coarse, m = [_case(p54, work, vin, fault, dt) for dt in (2, 1)]
            print('K701 weld', vin, fault, m, flush=True)
            ensure(all(abs(m[k]-coarse[k]) < .005 for k in m), ('timestep', coarse, m))
            ensure(m['running'] >= 4.85 and abs(m['command']) < .01 and
                   m['raw_min'] > 10 and m['peak'] < 6, ('invalid stimulus', m))
            if fault in ('opto_short', 'mos_open'):
                ensure(m['uv_max'] > 1.223 and m['feed_max'] > 1 and
                       m['j101'] >= 4.85, ('missed live output', m))
                continue
            ensure(m['uv_max'] < .45 and m['aux_max'] < .4, ('inhibit failed', m))
            if fault == 'efuse_short':
                ensure(m['feed_max'] > .0001, ('missed U702 short', m))
            else:
                ensure(abs(m['feed_max']) < 21e-6, ('sustained feed', m))
            history[fault] = m['j703']
            if fault in ('open', 'no_qod', 'standby', 'standby_no_qod'):
                # Independent lumped RC sanity check for the first 49 ms.
                # Ignore small wiring drops and switch delays. This checks
                # the model arithmetic, not the motor's brownout behavior.
                conductance = .051/5 if fault.startswith('standby') else 1e-7
                if not fault.endswith('no_qod'):
                    conductance += 1/490
                expected = m['running'] * exp(-.049*conductance/.00116062)
                print('49 ms RC estimate', fault, expected, flush=True)
                ensure(abs(expected-m['j703']) < .010, ('decay discrepancy', expected, m))
            if fault == 'no_qod':
                ensure(m['j703'] > 4.85, ('masked stored energy', m))
                print('Control: no QOD, external load 10 Mohm')
            elif fault in ('open', 'standby', 'standby_no_qod'):
                if fault != 'standby_no_qod':
                    baseline = history['no_qod' if fault=='open' else 'standby_no_qod']
                    ensure(m['j703'] < baseline-.05, ('missing QOD response', m))
                if fault == 'standby':
                    ensure(m['j703'] < history['open'], 'missing standby load')
            elif fault != 'idle':
                ensure(max(abs(m[k]) for k in ('j703', 'j101')) < .1, ('loaded decay', m))
    print('PASS conditional welded K701 isolation. Double faults detected. Bench shutdown open.')


if __name__ == '__main__':
    base = Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'weld81'
    base.mkdir(parents=True, exist_ok=True)
    run(base)
