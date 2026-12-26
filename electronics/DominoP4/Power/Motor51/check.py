"""Replay the P51 comparison against the historical direct-drive stack."""
import hashlib, re, subprocess, sys, tempfile
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2] / 'spice/stack.cir'
# SPICE treats the first physical line as a title. Bind the actual circuit,
# including the control stanza, and use these same bytes for the replay.
source = BASE.read_bytes()
if hashlib.sha256(source.partition(b'\n')[2]).hexdigest() != '51cc2def797b75db4bdb2cd3b8056d66c6705ff44a9953bd9ce2ddbbdc2b5daf':
    raise ValueError("Review stack changes before running Motor51")
deck = source.decode()

def netlist(fixed, step, high=False, rleg=.012, axis=1.47, highline=False):
    text = deck.split('.control')[0]
    def edit(a,b):
        nonlocal text
        if text.count(a)!=1: raise ValueError(a)
        text = text.replace(a,b)
    edit('Vadapter adapter 0 12', 'Vadapter adapter 0 '+('12.66' if highline else '11.34'))
    edit('Rlead adapter J501 50m','Rlead adapter J501 120m')
    edit('.tran 2u 60m',f'.tran {step}u 85m')
    # Delay the same demand and stop waveforms by 25 ms to allow startup.
    edit('1.5 4m 50u 50u 8m 30m','1.5 29m 50u 50u 8m 65m')
    edit('1.47 5m 100u 100u 5m 30m',f'{axis} 30m 100u 100u 5m 65m')
    edit('13m 5 13.01m 0 25m 0 25.01m','38m 5 38.01m 0 50m 0 50.01m')
    if fixed:
        sign = 1 if high else -1
        rt = 100000*(1+sign*.001)
        rb = 24300*(1-sign*.001)
        v = (1+.015*sign)*(1+rt/rb)+sign*50e-9*rt
        edit('Rpair J10 lead 6m', f'.param setpoint={v} rleg={rleg}\n'+(HERE/'motor.cir').read_text())
        edit('Rreturn torso_rtn 0 6m','Rreturn torso_rtn 0 {rleg}')
    return text + """
.control
set noaskquit
foreach contact_r 0.005 0.02 0.1
 altermod K1 ron=$contact_r
 run
 meas tran vmin min v(local5) from=30m to=35m
 meas tran vmax max v(local5) from=0 to=85m
 meas tran audio_min min v(audio) from=29m to=37m
 let amps = -i(Vadapter)
 meas tran steady max amps from=29m to=37m
 meas tran released find v(local5) at=84m
end
alter Venable=0
run
meas tran inhibited max v(local5) from=0 to=85m
meas tran independent_audio find v(audio) at=33m
alter Venable=3.3
alter Vstuck=5
run
meas tran stuck_reset max v(local5) from=0 to=85m
alter Vstuck=0
alter Vadapter=0
run
meas tran dead_servo max v(local5) from=0 to=85m
meas tran dead_audio max v(audio) from=0 to=85m
.endc
.end
"""

def run(out,name,*args):
    path = out/(name+'.cir')
    path.write_text(netlist(*args))
    log = path.with_suffix('.log')
    with log.open('xb') as f:
        subprocess.run(['ngspice','-n','-b',path],cwd=out,stdout=f,stderr=subprocess.STDOUT,check=True)
    raw = log.read_text()
    if re.search(r'(?im)\b(error|fatal|failed|fail|aborted)\b',raw): raise ValueError(log)
    def get(key,n=3):
        a=[float(x) for x in re.findall(r'(?m)^'+key+r'\s*=\s*([-+0-9.eE]+)',raw)]
        if len(a)!=n: raise ValueError((key,log))
        return a
    for key in ['dead_servo','dead_audio','stuck_reset','inhibited','released']:
        if key=='released':
            print('capacitor residual',get(key))
            if not args[0]: continue
        if max(map(abs,get(key,3 if key=='released' else 1)))>1e-6: raise ValueError((key,log))
    if get('independent_audio',1)[0]<4.75: raise ValueError(log)
    values = {k:get(k) for k in ['vmin','vmax','audio_min','steady']}
    print(name,values,flush=True)
    return values

if __name__=='__main__':
    root=Path(sys.argv[1]).expanduser().resolve()
    if not root.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()): raise ValueError(root)
    root.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(dir=root))
    print(out,flush=True)
    original=run(out,'original',False,2)
    if max(original['vmin'])>=4.85: raise ValueError('Original fault not reproduced')
    low=run(out,'low',True,2)
    fine=run(out,'fine',True,1)
    for k in low:
        if max(abs(a-b) for a,b in zip(low[k],fine[k]))>.001: raise ValueError(k)
    hi=run(out,'high',True,2,True,.012,1.47,True)
    stress=run(out,'upper_draw',True,2,True)
    for case in (low,fine,hi,stress):
        if min(case['vmin'])<4.85 or max(case['vmax'])>6 or min(case['audio_min'])<4.75 or max(case['steady'])>=4:
            raise ValueError(case)
    if min(run(out,'aged_j101',True,2,False,.025)['vmin'])>=4.85: raise ValueError('Contact fault not detected')
    print('PASS modeled 4.41 A + 1.5 A load and command cutoff. No hardware acceptance.',flush=True)
    extra=run(out,'sensitivity_5220mA',True,2,True,.012,1.74)
    if max(extra['steady']) < 4:
        raise ValueError('Historical shared-feed overload was not reproduced')
    print('Historical shared-feed control_detected=overload', max(extra['steady']), flush=True)
    # Compare against the actual split harness using installed wire lengths,
    # the current divider and both input and output limit screens.
    import runpy
    p54 = runpy.run_path(str(HERE.parents[3]/'tools/p4-power54-rails.py'))
    p54['overload'](out)
    print('PASS 5.22 A three-branch demand model. Physical limits unqualified.', flush=True)
