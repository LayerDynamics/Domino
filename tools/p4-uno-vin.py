"""Separate physical UNO Q VIN data, rated-output sensitivities and 25 W bench stress."""
import argparse
import csv
import math
import os
from pathlib import Path
import runpy
import tempfile

t = runpy.run_path(str(Path(__file__).with_name('p4-head-thermal.py')))
spec, require = t['spec'], t['require']
MIN_RESERVE = 21.3358
# Additional J207 loop sensitivity including both terminations, not measured.
MONITOR_STRESS_FLOOR = 12.50
J207_SCREEN_OHM = .050
GUARD = 2970/(920*1.001)


def adc73_current(signal, reference, zero, gain):
    """A2 and A3 in volts. Use measured differential zero and V/A."""
    require(all(math.isfinite(x) for x in (signal,reference,zero,gain)) and
            0 < signal < 3.3 and 1.60 <= reference <= 1.70 and
            abs(signal-reference) < 1.15 and abs(zero) < .05 and
            .070 <= gain <= .085, 'invalid CT155 channel or calibration')
    return (signal-reference-zero)/gain


def read_trace(path, calibration=None):
    """Loaded interval only. Use simultaneous samples, explicit absolute errors."""
    header='unit,workload,source,time_us,vin_v,vin_a,unc_v,unc_a'.split(',')
    if calibration is not None:
        header[5:6]=['a2_v','a3_v']
    with path.open(newline='') as stream:
        rows=csv.DictReader(stream)
        require(rows.fieldnames==header,'missing or reordered VIN channels')
        last=None
        energy=0.
        peak=upper=0.
        for row in rows:
            require(None not in row and all(v and v.strip() for v in row.values()),'missing VIN field')
            identity=tuple(row[k] for k in header[:3])
            require(identity[2]=='vin_only','exclude USB, battery and 5V_SYS backfeed')
            if calibration is None:
                ts,v,i,dv,di=(float(row[k]) for k in header[3:])
            else:
                ts,v,a2,a3,dv,di=(float(row[k]) for k in header[3:])
                i=adc73_current(a2,a3,*calibration)
            require(all(map(math.isfinite,(ts,v,i,dv,di))) and ts>=0 and
                    v>dv>0 and i>=0 and di>0,'invalid VIN reading or uncertainty')
            power=v*i
            peak=max(peak,power)
            upper=max(upper,(v+dv)*(i+di))
            if last is None:
                start=ts
                unit=identity
            else:
                require(unit==identity and 0<ts-last<=2,'mixed run, missing samples or time reversal')
                energy+=(power+prior)*.5*(ts-last)
            prior,last=power,ts
        require(last is not None and last-start>=100000,'need at least 100 ms loaded capture')
    return dict(unit=unit[0],workload=unit[1],duration_ms=(last-start)/1000,
                mean_W=energy/(last-start),sample_peak_W=peak,upper_sample_W=upper)


def regression(folder):
    # No 25 W command is issued to an UNO. Preserve the overload stimulus
    # on an equivalent load independently of the 4 A U2803 output rating.
    floor = spec['STRESS_SOURCE_MIN']
    t['audit'](folder)
    # Existing tolerance + symmetric ripple assumption. No trim can cover both ends.
    low_trim=(floor+.120)/(1-.0175)
    high_trim=(12.66-.120)/(1+.0175)
    require(low_trim>high_trim,'recheck UHP qualification')
    print('OPEN existing UHP source. Required trim >=',low_trim,'and <=',high_trim)
    for tag,vin,compute,eff,extra in [
            ('original',spec['UHP_LOW'],25,.90,10),
            ('near_miss',12.30,25,.90,100),
            ('rated5V',spec['UHP_LOW'],20/1.005,.90,100),
            ('high_output',spec['UHP_LOW'],21.2,.80,100),
            ('fixture',floor,25,.90,10),
            ('high_cap',floor,25,.90,100),
            # Budget 150 mW extra at the 5 V converter for HO 6-P/SP33
            # (25 mA maximum at 3.3 V). Keep the full original fixture too.
            ('monitor20',spec['UHP_LOW'],20+.150,.90,100),
            ('monitor25',12.40,25+.150,.90,100),
            ('loop20',spec['UHP_LOW'],20.15,.90,100),
            ('loop_miss',12.40,25.15,.90,100),
            ('loop25',MONITOR_STRESS_FLOOR,25.15,.90,100),
            ('loop_high',12.66,25.15,.90,100),
            ('upper',12.66,25,.90,100)]:
        params=(11.1,10,47,.05,True,eff) if extra==10 else (13.32,100,56.4,.01,True,eff)
        edges=[(4.95,0)] if tag in ('original','near_miss') else [(4.95,0),(0,4.95)]
        for edge in edges:
            pair=[]
            for step in (2,1):
                v,issues,reserve=t['evaluate'](folder,tag+str(edge[0])+'_',params,step,
                    source=vin,compute_w=compute,stimulus=edge,
                    vin_loop=J207_SCREEN_OHM if tag.startswith('loop') else 0.)
                pair.append(v)
                print('VIN case',tag,step,edge,'total A',v['total'],'reserve mA',reserve)
                if tag=='original':
                    require(abs(v['total']-12.0836)<.0002 and reserve<0 and 'total' in issues,
                            'original overload missed')
                elif tag=='near_miss' or (tag=='loop_miss' and edge[0]):
                    require(v['total']<12 and reserve<MIN_RESERVE,'missing head-only failure')
                else:
                    require(not issues and reserve>=MIN_RESERVE and v['total']<12 and
                            min(v['loaded_remote'],v['loaded_out'],v['j51'])>=10.8 and
                            v['buck']>=10.1 and v['panel_current']<1 and
                            v['m']<2970/(t['p']['P51']['ILM']['m']*1.001) and
                            v['split_v']>=11.88 and v['settled']>2,(tag,issues,v))
                    if compute>=25:
                        spec['stress_source'](vin,12.66,spec['TRUNK_MOHM'],v['total'])
            t['fault']['compare'](*pair,{'mid_time':2e-6,'gate_time':2e-6})
    print('PASS conditional simulation. Existing 12.31 V trim does not qualify for 25 W stress.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'vin')
    parser.add_argument('--trace',type=Path,help='Analyze a synchronized VIN-only CSV trace')
    parser.add_argument('--adc73',nargs=2,type=float,metavar=('ZERO_V','GAIN_V_PER_A'))
    args=parser.parse_args()
    if args.adc73 and not args.trace:
        parser.error('--adc73 requires --trace')
    if args.trace:
        print('VIN input only, excludes full branch, source and hardware qualification',read_trace(args.trace,args.adc73))
        raise SystemExit(0)
    base=args.out.expanduser().resolve()
    require(base.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()),'private evidence directory required')
    base.mkdir(parents=True,exist_ok=True)
    regression(Path(tempfile.mkdtemp(dir=base)))
