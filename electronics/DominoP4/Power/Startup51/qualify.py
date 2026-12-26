"""Startup51 demand envelope, no hardware access. See README for limits."""
import os
from pathlib import Path
import csv, argparse, tempfile, subprocess, re, runpy, math

HERE = Path(__file__).resolve().parent
STACK = runpy.run_path(str(HERE.parents[3] / "tools/p4-option-power.py"))
HF = STACK["HF"]
# TPS259470L eq. 5, ±10% threshold, ±0.1% resistors
with (HERE/'branches.csv').open() as f:
    branches = {r['ref']:r for r in csv.DictReader(f)}
ILM = {k:int(branches[ref]['ILM_ohm']) for k,ref in zip('ham',('U801','U802','U702'))}
if ILM != dict(h=920, a=1820, m=953) or any(int(b['DVDT_pF'])!=2700 for b in branches.values()):
    raise ValueError('Requalify changed startup parts')
def bounds(r):
    return 3334*.90/(r*1.001),3334*1.10/(r*.999)

def simulate(folder, name, vin=11.34, rate=1.6, head=25/.9+3.6, motor=4.41,
             audio=1.5, headuf=147, motoruf=100, audiouf=100, step=4,
             early=False, inhibited=False, ss=1.6, head_start=1.0, extra=0., head_r=None, motor_v=5.115,
             split=False, shared=.015, head_pair=None, motor_r=None):
    """Rate V/ms. ss ms to 90%. head_start fraction of slew before full power."""
    # The old tee remains an adverse control. The split supplies three distinct
    # positive/return pairs. Each R is round-trip resistance including return.
    deck = ['Startup51 demand' + (' at the split' if split else ' legacy shared tee'),
            f'Vsource upstream 0 {vin}',f'Rshared upstream src {max(1e-8, shared if split else 0)}',
            'Vtorso src ft 0','Vhead src fh 0',
            f'Rft ft tee {HF["MAX_PAIR_OHM"]+.020}',
            f'Rfh fh h_in {(HF["MAX_PAIR_OHM"] if head_pair is None else head_pair)+extra}',
             'Ra tee a_in 5m','Vmotor src fm 0' if split else 'Vmotor tee fm 0',
            f'Rm fm m_in {.125 + (.130 if split else 0)}']
    end = 60 + vin/rate + ss/.9 + 15
    for branch,delay,cap in [('h',1,headuf),('a',1,audiouf),('m',60,motoruf)]:
        # A series-controlled source models the voltage lost in the charging FET.
        # Return all current to the correct input. Do not clip demand at ILIM.
        ramp = f'max(0,(time-{delay}m)*{rate*1000})'
        if inhibited and branch=='m':
            ramp='0'
        deck += [f'B{branch} {branch}_in {branch}_reg V=max(0,v({branch}_in)-({ramp}))',
                 f'Vs{branch} {branch}_reg {branch}_sense 0',
                 f'Rswitch{branch} {branch}_sense {branch} {(.0534 if split and branch in ("h","a") else .045)}',
                 f'C{branch} {branch} 0 {cap}u']
    def unit(start, duration):
        return f'min(1,max(0,(time-{start}m)/{duration}m))'
    def load(node, watts):
        deck.append(f'Bload{node} {node} 0 I=({watts})/max(1,v({node}))')
    load('h',f'{head}*{unit(1+vin/rate*head_start,.3)}')
    load('a',f'{5*(audio+.25)/.85}*{unit(1+vin/rate,.3)}')
    start = 60+vin/rate
    tss = ss/.9
    frac = unit(start,tss)
    run = unit(start+(0 if early else tss+3.75+2),.1)
    # 668.1 uF +20%, two-phase ramp and load, no motor stall before PGOOD.
    charge = .0006681*1.2*motor_v/(tss*.001)
    load('m', '0' if inhibited else
         f'{motor_v}*({frac})*(.15+{motor-.15}*{run}+{charge}*(time<{start+tss}m))/.85')
    deck += [f'.tran {step}u {end}m 0 {step}u','.control','run']
    for metric,expr in [('total','-i(Vsource)'),('ft','i(Vtorso)'),('fh','i(Vhead)'),
                        ('fm','i(Vmotor)'),('h','i(Vsh)'),('a','i(Vsa)'),('m','i(Vsm)')]:
        deck += [f'let demand={expr}',f'meas tran pk_{metric} max demand',
                 'let demand_sq=demand*demand',
                 f'meas tran i2t_{metric} integ demand_sq']
    deck += ['meas tran split_min min v(src)', 'meas tran head_min min v(h) from='+str(end-5)+'m to='+str(end)+'m',
             'meas tran motor_end find v(m) at='+str(end-1)+'m',
             'meas tran torso_min min v(tee) from='+str(end-5)+'m to='+str(end)+'m',
             'quit','.endc','.end']
    cir = folder/(name+'.cir')
    cir.write_text('\n'.join(deck)+'\n')
    log = folder/(name+'.log')
    with log.open('x') as f:
        subprocess.run(['ngspice','-n','-b',str(cir)],stdout=f,stderr=subprocess.STDOUT,
                       cwd=folder,check=True)
    text=log.read_text()
    if re.search(r'(?im)\b(error|failed|fatal|aborted)\b',text):
        raise RuntimeError(log)
    vals={k:float(v) for k,v in re.findall(r'(?m)^((?:pk_|i2t_)\w+|split_min|head_min|motor_end|torso_min)\s*=\s*([+eE.\d-]+)',text)}
    if len(vals)!=18 or not all(map(math.isfinite,vals.values())):
        raise RuntimeError(log)
    limits=dict(total=min(HF['SOURCE_A'],STACK['MATE_A']),ft=HF['FUSE_A'],fh=HF['FUSE_A'],
                **{k:bounds(r)[0] for k,r in ILM.items()})
    if split:
        limits.update(total=min(HF['SOURCE_A'],12.), fm=HF['FUSE_A'])
    if motor_r is not None:
        limits['m']=bounds(motor_r)[0]
    if head_r is not None:
        limits['h']=bounds(head_r)[0]
    faults=[k for k,m in limits.items() if vals['pk_'+k]>=m]
    if vals['head_min'] < 10.8 or vals['torso_min'] < 10.8:
        faults.append('undervoltage')
    if (inhibited and abs(vals['motor_end'])>1e-5) or (not inhibited and vals['motor_end']<10.04):
        faults.append('motor')
    panel_spec = runpy.run_path(str(HERE.parent/'Panel51/check.py')) if split else None
    if split and shared*1000 > panel_spec['TRUNK_MOHM']:
        faults.append('shared_loss')
    if split and vals['split_min'] < panel_spec['SOURCE']:
        faults.append('split_floor')
    print(name, *(f'{k}={v:.5f}' for k,v in vals.items() if not k.startswith('i2t')), faults)
    return vals,faults

def check_j3(directory, combined, legacy=False):
    panel=runpy.run_path(str(HERE.parent/'Panel51/check.py'))
    # Simultaneous peak demand at the high-output resistor corner.
    # This is the first-stage demand surrogate. The dynamic converter
    # and OVP checks remain separate in p4-power54-rails.py.
    motor_high=1.015*(1+68100*1.001/(16000*.999))+50e-9*68100*1.001
    for name,source,common,expected in [
            ('j3_low',panel['UHP_LOW'],panel['TRUNK_MOHM']/1000,set()),('j3_high',12.66,0.,set()),
            ('j3_stock',12.00,.015,{'shared_loss'}),
            ('j3_loss',11.85,.015,{'h','shared_loss','split_floor'}),
            ('j3_brownout',11.70,.015,{'h','shared_loss','split_floor','undervoltage'})]:
        if legacy:
            name = 'legacy33_'+name
        elif name=='j3_loss':
            expected={'shared_loss','split_floor'}
        previous=None
        for step in (2,1):
            result,issues=simulate(directory, name+str(step), vin=source,
                motor=5.22, motor_v=motor_high, head=combined, split=True,
                head_pair=panel['WIRE_TARGET'], shared=common, step=step)
            if set(issues)!=expected:
                raise ValueError((name,issues,expected))
            if previous and any(abs(result[k]-previous[k])>.005 for k in result):
                raise ValueError(name+' step sensitivity')
            previous=result
            if not issues:
                panel['check_j3_source'](source,source,1000*common,result['pk_total'])
                print(name, 'head current margin A',bounds(ILM['h'])[0]-result['pk_h'],
                      'head voltage margin V',result['head_min']-panel['FLOOR'])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'start51')
    parser.add_argument('--baseline',action='store_true',help='Replay legacy relay spike and adapter-off controls')
    args=parser.parse_args()
    root=args.out.resolve()
    if HERE.parents[3] in [root,*root.parents]:
        raise ValueError('Use an external evidence path')
    root.mkdir(parents=True,exist_ok=True)
    directory=Path(tempfile.mkdtemp(dir=root))
    print('Evidence',directory,flush=True)
    if args.baseline:
        for step in (2,1):
            if STACK['spice'](directory,step)[-1] <= 8.5:  # original adapter limit
                raise ValueError('Legacy inrush failure did not reproduce')
    head_max=bounds(ILM['h'])[0]
    if bounds(ILM['h'])[1]>=HF['FUSE_A']:
        raise ValueError('Head upper current limit reaches 4 A')
    print('Threshold ranges A', {k:bounds(r) for k,r in ILM.items()})
    print('Head static W at low ILM',head_max*(11.34-.165*head_max))
    # Upper-bound load during the final portion of the Panel51 ramp.
    # 470 uF plus C54, +20%, 47 nF -5%, maximum slew current.
    panel_amp = 1 + 471e-6*1.2*3.82e-6/(47e-9*.95)
    # Use the 10.8 V floor for the worst branch loss, then verify that floor.
    combined = 25/.9 + 10.8*(5.1*panel_amp/(.8*(10.8-.7))+.010)
    print('Combined fast panel ramp head W',combined)
    check_j3(directory, combined)
    print('Legacy 33 nF shared-tee and source fault regression stimuli')
    combined = 25/.9 + 10.8*(5.1*(1+471e-6*1.2*3.82e-6/(33e-9*.95))/(.8*(10.8-.7))+.010)
    check_j3(directory, combined, legacy=True)
    reference=None
    for name,options in [('fast',{}),('panel_ramp',dict(head=combined)),('panel_fine',dict(head=combined,step=2)),('display_full',dict(head=35)),('display_fine',dict(head=35,step=2)),('fine',dict(step=2)),('high',dict(vin=12.66)),
                         ('hot_target',dict(head=combined,extra=-.030,motor_v=5.21)),
                         ('hot_target_fine',dict(head=combined,extra=-.030,motor_v=5.21,step=2)),
                         ('slow',dict(rate=.25,ss=2.7)),('off',dict(inhibited=True)),
                         ('nominal',dict(vin=12,rate=2/2.7,ss=2.2))]:
        data,faults=simulate(directory,name,**options)
        if faults: raise ValueError((name,faults))
        if name=='hot_target': target=data
        if name=='hot_target_fine' and any(abs(data[k]-target[k])>.005 for k in data):
            raise ValueError('Hot target timestep sensitivity')
        if name=='panel_ramp': ramp=data
        if name=='panel_fine' and any(abs(data[k]-ramp[k])>.005 for k in data):
            raise ValueError('Combined ramp timestep sensitivity')
        if name=='display_full': full=data
        if name=='display_fine' and any(abs(data[k]-full[k])>.005 for k in data):
            raise ValueError('Full display timestep sensitivity')
        if name=='fast': reference=data
        if name=='fine' and any(abs(data[k]-reference[k])>.005 for k in data):
            raise ValueError('Timestep sensitivity')
    for name,expected,options in [
        ('stall_at_ramp','ft',dict(early=True)),('high_axis','m',dict(motor=5.22,motor_r=1020)),
        ('old_head_limit','h',dict(head=35,head_r=931)),('excess_head','h',dict(head=36)),('early_head','fh',dict(head_start=.6)),
        ('bulk','fh',dict(headuf=3000)),('ss_fault','total',dict(ss=.2)),
        ('ramp_extra_1m','undervoltage',dict(head=combined,extra=.001)),('aged','undervoltage',dict(extra=.10))]:
        _,faults=simulate(directory,name,**options)
        if expected not in faults: raise ValueError((name,'missing control',expected))
    print('Conditional demand screen complete. Physical startup, SOA, fuse and load timing open.')

if __name__=='__main__':
    main()
