"""Compare simultaneous external DC measurements with CT155 on a VIN-only unit.

This is a recording analyzer, never a control program. Never presume that the
sensor measures total supply or head-branch current. Input units and test setup
are defined in electronics/DominoP4/Power/HeadFeed/ct155.md.
"""
import argparse
import contextlib
import sys
import csv
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
with contextlib.redirect_stdout(sys.stderr):
    vin = runpy.run_path(str(ROOT/'tools/p4-uno-vin.py'))
require = vin['require']
IDENTITY = 'assembly_sha256,unit,reference_id,source,workload'.split(',')
READINGS = ('time_us,vin_v,vin_a,a2_v,a3_v,supply_v,total_a,head_a,'
            'u_vin_v,u_vin_a,u_diff_v,u_supply_v,u_total_a,u_head_a').split(',')


def compare(stream, revision, zero, gain):
    reader = csv.DictReader(stream)
    require(reader.fieldnames == IDENTITY+READINGS, 'wrong instrument columns')
    identity = None
    excess = loaded = 0.0
    low, high, peak, error, watts, energy, head, total = float('inf'), 0, 0, 0, 0, 0, 0, 0
    for row in reader:
        require(None not in row and all(v and v.strip() for v in row.values()), 'incomplete sample')
        key = tuple(row[k] for k in IDENTITY)
        require(key[0] == revision and key[3] == 'vin_only', 'wrong assembly or source')
        data = [float(row[k]) for k in READINGS]
        require(all(map(isfinite,data)) and min(data[8:]) > 0, 'invalid channels or uncertainty')
        ts,v,i,s,r,bus,current,branch,dv,di,ds,db,dc,dh = data
        require(ts >= 0 and 7 <= v-dv and v+dv <= 24 and i >= 0 and
                current >= 0 and branch >= 0, 'invalid VIN measurement')
        require(10.8 <= v-dv and v+dv <= 12.66, 'remote voltage outside project window')
        require(i-di <= branch+dh and branch-dh <= current+dc and i-di <= current+dc, 'inconsistent current topology')
        estimate = vin['adc73_current'](s,r,zero,gain)
        # Include both independent reference error and ADC differential uncertainty.
        error = max(error,abs(estimate-i)+di+ds/gain)
        low,high = min(low,bus-db),max(high,bus+db)
        head,total = max(head,branch+dh),max(total,current+dc)
        peak = max(peak,(v+dv)*(i+di))
        if identity is None:
            identity = key
            start = ts
        else:
            require(identity == key and 0 < ts-last <= 2, 'gap or mixed acquisition')
            # Permit short charge-storage excursions but reject sustained
            # upstream/downstream inversion over the complete interval.
            excess += (prior_drop+v-dv-bus-db)*.5*(ts-last)
            if was_loaded and i>di and branch>dh and current>dc:
                loaded += ts-last
            energy += (v*i+watts)*.5*(ts-last)
        prior_drop = v-dv-bus-db
        was_loaded = i>di and branch>dh and current>dc
        last,watts = ts,v*i
    require(identity is not None and last-start >= 100000,'insufficient capture')
    require(loaded>0,"no resolved load")
    require(excess<=0,"sustained downstream overvoltage")
    reserve = 1000*(vin['GUARD']-head)
    result = dict(unit=identity[1],reference=identity[2],workload=identity[4],
                  sample_peak_upper_W=peak,mean_W=energy/(last-start),
                  sensor_error_bound_mA=1000*error,head_reserve_mA=reserve,
                  source_min_V=low,source_max_V=high,total_upper_A=total)
    # Screen against the monitored stress design. An ordinary workload cannot
    # qualify the source at other loads or temperatures.
    result['findings'] = [name for name,failed in (
        ('CT155 error consumes reserve',1000*error >= vin['MIN_RESERVE']),
        ('head reserve',reserve < vin['MIN_RESERVE']),
        ('supply overload',total > 12),
        ('monitored stress voltage window',low < vin["MONITOR_STRESS_FLOOR"] or high > 12.66)) if failed]
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--zero-v', type=float, required=True)
    parser.add_argument('--gain-v-a', type=float, required=True)
    args = parser.parse_args()
    assembly = ROOT/'mechanical/domino-p4-electronics.FCStd'
    rev = sha256(assembly.read_bytes()).hexdigest()
    with args.capture.open(newline='') as stream:
        result = compare(stream,rev,args.zero_v,args.gain_v_a)
    require(rev == sha256(assembly.read_bytes()).hexdigest(),'assembly changed')
    print(json.dumps(dict(scope='sampled interval only',assembly=rev,**result),indent=2))
    raise SystemExit(int(bool(result['findings'])))
