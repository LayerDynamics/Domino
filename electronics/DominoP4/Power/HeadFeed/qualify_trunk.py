"""Screen a measured DC trunk. Resistances in mOhm, upper uncertainties included.

Each measurement is an independent Kelvin reading on the unpowered, isolated
harness. leg is Positive/Return, outlet is FT/FM/FH. pair total is computed
across all possible source/return combinations. No live mains operations.
"""
import argparse
import csv
import hashlib
import math
from pathlib import Path
import runpy
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
MODEL = HERE.parents[3] / 'mechanical/domino-p4-electronics.FCStd'
CUT = {'Positive':74, 'Return':89}
LIMIT = runpy.run_path(str(HERE.parent/'Panel51/check.py'))['TRUNK_MOHM']


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def wire(ohm_per_kft, length_mm, temp):
    # TE 55A0111 Table I maximum at 20 C. Approximate copper correction.
    return ohm_per_kft * length_mm / 304.8 * (1 + .004*(temp-20))


def routes():
    with zipfile.ZipFile(MODEL) as archive:
        root = ET.fromstring(archive.read('Document.xml'))
    for leg, limit in CUT.items():
        prop=root.find(f'./ObjectData/Object[@name="DCTrunk{leg}"]/Properties/'
                       'Property[@name="MaxCut"]/Float')
        require(prop is not None and float(prop.get('value'))==limit,'CAD cut limit mismatch')
    return {leg:float(root.find(f'./ObjectData/Object[@name="DCTrunk{leg}"]/Properties/'
            'Property[@name="RouteLength"]/Float').get('value')) for leg in CUT}


def read_trace(stream):
    reader=csv.DictReader(stream,strict=True)
    fields=reader.fieldnames or []
    require(fields and len(set(fields))==len(fields), 'missing or duplicate CSV columns')
    rows=list(reader)
    require(all(None not in r and None not in r.values() for r in rows),'ragged CSV row')
    return rows


def measured(rows, revision, lengths, *, band=85):
    require(band in (85,105), "unknown screening temperature")
    paths = {}
    unit = None
    common = {}
    intervals = {}
    for row in rows:
        leg, branch = row['leg'], row['outlet']
        key = leg, branch
        require(row['assembly_sha256']==revision, 'revision mismatch')
        if unit is None:
            unit = row['unit'].strip()
        require(unit and unit==row['unit'].strip() and row['aged']=='1', 'unit or aging')
        require(leg in CUT and branch in ('FT','FM','FH') and key not in paths, 'unknown or duplicate leg')
        cut, insertion, weld_capture, slack, temp, copper, terminal, weld, total, error = [
            float(row[k]) for k in ('cut_mm','insert_mm','capture_mm','slack_mm','temp_c',
                                    'wire_mohm','terminal_mohm','weld_mohm','leg_mohm','uncertainty_mohm')]
        require(all(math.isfinite(x) and x>0 for x in
                    (cut,insertion,weld_capture,slack,temp,copper,terminal,weld,total,error)), 'invalid reading')
        require(CUT[leg]-2<=cut<=CUT[leg] and lengths[leg]+.25+insertion+weld_capture+slack<=cut, 'cut or slack')
        # Conductors enter along X. Even without insulation the installed
        # 8 mm envelope cannot contain a longer axial capture.
        require(weld_capture<8, 'weld capture leaves no insulation allowance')
        require(cut-lengths[leg]>18.25, 'insufficient termination allowance')
        dimensions = cut,insertion,weld_capture,slack
        require(common.setdefault(leg,dimensions)==dimensions, 'inconsistent shared geometry')
        require(band<=temp<=band+1 and copper+error<=1.4*cut/sum(CUT.values()), 'wire temperature or loss')
        # All three outlets use the same piece of wire and PSU termination.
        # Uncertainty must include drift over this one-degree test band.
        for part,value in [('wire',copper),('terminal',terminal)]:
            a,b=intervals.get((leg,part),(-math.inf,math.inf))
            a,b=max(a,value-error),min(b,value+error)
            require(a<=b, 'inconsistent shared '+part)
            intervals[leg,part]=a,b
        require(terminal+error<=.35 and weld+error<=.10, 'joint budget')
        require(abs(total-copper-terminal-weld)<=4*error, 'inconsistent Kelvin readings')
        # A single wire + terminal must also explain each direct leg
        # reading after subtracting its independently measured weld.
        lo, hi = intervals.get((leg,'shared'),(-math.inf,math.inf))
        w,t = intervals[leg,'wire'], intervals[leg,'terminal']
        lo=max(lo,w[0]+t[0],total-weld-2*error)
        hi=min(hi,w[1]+t[1],total-max(0,weld-error)+error)
        require(lo<=hi, 'inconsistent shared Kelvin sum')
        intervals[leg,'shared']=lo,hi
        paths[key]=total+error
    require(len(paths)==6, 'incomplete outlet coverage')
    worst=sum(max(v for (k,_),v in paths.items() if k==leg) for leg in CUT)
    require(worst<=LIMIT, 'hot aged loop exceeds limit')
    return worst


def self_test(lengths):
    rows=[dict(leg=k,outlet=o,assembly_sha256='test',unit='fixture',aged='1',cut_mm=CUT[k],
               insert_mm=7,capture_mm=5,slack_mm=3,temp_c=85,wire_mohm=.008*CUT[k],
               terminal_mohm=.3,weld_mohm=.08,leg_mohm=.008*CUT[k]+.38,uncertainty_mohm=.005)
          for k in CUT for o in ('FT','FM','FH')]
    measured(rows,'test',lengths)
    bad=[rows[:-1],rows+[rows[0]]]
    for k,v in dict(cut_mm=80,insert_mm=14,slack_mm=0,aged='0',temp_c=25,
                    assembly_sha256='other',terminal_mohm=.36,weld_mohm=.11,
                    leg_mohm=.01,uncertainty_mohm=math.nan,unit='').items():
        bad.append([dict(rows[0],**{k:v})]+rows[1:])
    for change in [dict(insert_mm=6),dict(capture_mm=4),dict(slack_mm=1),
                   dict(temp_c=200),dict(wire_mohm=.100,leg_mohm=.48),
                   dict(terminal_mohm=.05,leg_mohm=.008*74+.13)]:
        bad.append([dict(rows[0],**change)]+rows[1:])
    bad.append([dict(r,insert_mm=6,capture_mm=8,slack_mm=2) for r in rows])
    # Individually plausible totals, mutually impossible common resistance.
    bad.append([dict(r,leg_mohm=r['leg_mohm']+(.015 if r['outlet']=='FT' else -.015))
                for r in rows])
    # Worst positive and return are deliberately on different outlets.
    mixed=[]
    for row in rows:
        positive=row['leg']=='Positive'
        peak=row['outlet']==('FT' if positive else 'FM')
        copper=.63 if positive else .758
        joint=.094 if peak else .05
        mixed.append(dict(row,wire_mohm=copper,terminal_mohm=.344,weld_mohm=joint,
                          leg_mohm=copper+.344+joint+(.019 if peak else 0)))
    try:
        measured(mixed,'test',lengths)
    except ValueError as exc:
        require(str(exc)=='hot aged loop exceeds limit','wrong cross-branch rejection')
    else:
        raise ValueError('missed worst cross-branch loop')
    for sample in bad:
        try:
            measured(sample,'test',lengths)
        except ValueError:
            continue
        raise ValueError('missed negative control')
    print('Synthetic controls rejected',len(bad)+1)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--trace',type=Path)
    mode.add_argument('--self-test',action='store_true')
    parser.add_argument('--hot-trace',type=Path,help='Additional 105–106 C isolated coupon data for the same unit')
    args=parser.parse_args()
    if args.hot_trace and not args.trace:
        parser.error('--hot-trace requires --trace')
    lengths=routes()
    revision=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    print('assembly_sha256='+revision, 'routes_mm', lengths)
    for leg,n in lengths.items():
        require(0<n<CUT[leg]-20.25,'insufficient termination allowance')
    for temp in (20,60,85,105):
        copper=wire(2.02,sum(CUT.values()),temp)
        print(f'{temp} C wire_mOhm={copper:.5f} loop_if_joints_at_limits={copper+.9:.5f}')
    # Preserve the copper sublimit and both 18 mm design allowances.
    floor=sum(lengths.values())+2*18.25
    max_mm=1.4/wire(2.02,1,105)
    print(f'105 C max combined cut {max_mm:.3f} mm vs route plus allowances {floor:.3f} mm')
    print(f'106 C lot screening ceiling at full cuts {1.4/wire(1,sum(CUT.values()),106):.6f} ohm/kft at 20 C including uncertainty')
    require(wire(2.02,163,85)+.90<=LIMIT and wire(2.02,163,105)+.90>LIMIT,'temperature controls')
    print('14 AWG TE 55A0111 at 140 mm and 85 C plus joints',wire(3.06,140,85)+.90)
    if args.self_test:
        self_test(lengths)
        return 0
    if not args.trace:
        print('OPEN missing aged Kelvin measurements')
        return 2
    with args.trace.open() as f:
        rows=read_trace(f)
    print('Measured sample worst mOhm',measured(rows,revision,lengths))
    if args.hot_trace:
        with args.hot_trace.open() as f:
            hot=read_trace(f)
        worst=measured(hot,revision,lengths,band=105)
        def identity(data):
            return {(r['unit'].strip(),r['leg'],r['outlet'],*(float(r[k]) for k in
                    ('cut_mm','insert_mm','capture_mm','slack_mm'))) for r in data}
        require(identity(rows)==identity(hot), 'different unit or termination geometry')
        print('105–106 C sample worst mOhm',worst)
    else:
        print('OPEN no additional 105–106 C measurement')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
