"""Check the P52 external connections against KiCad XML, including isolated returns."""
from pathlib import Path
import csv
import xml.etree.ElementTree as ET

POWER=Path(__file__).resolve().parents[1]/'electronics/DominoP4/Power'


def read_links():
    with (POWER/'Power52.csv').open() as stream:
        return [(r['from'],r['to']) for r in csv.DictReader(stream)]


def pins(xml):
    nets={}
    for net in ET.parse(xml).findall('nets/net'):
        for p in net.findall('node'):
            key=p.get('ref')+'.'+p.get('pin')
            if key in nets:
                raise ValueError('Repeated pin '+key)
            nets[key]=net.get('name')
    return nets


def check(motor,start,links,*,protected=False):
    # The order of each pair is electrical, independent of placement and rotation.
    connectors={
        'J701':('RC.J10.1','RC.J10.2'),
        'J702':('Split.RET_M','FM.out'),
        'J703':('J101.1','J101.2'),
        'J801':('Split.RET_H','FH.out'),
        'J802':('S52.common','S51.common'),
        'J803':('J502.2','J502.1'),
        'J804':('J414.2','J414.1'),
    }
    expected=set()
    for j,pair in connectors.items():
        for i,end in enumerate(pair,1):
            pin=f'{j}.{i}'
            expected.add((pin,end) if j in ('J703','J802','J804') else (end,pin))
    if len(links)!=len(expected) or set(links)!=expected:
        raise ValueError('Harness destination or polarity changed')
    def separate(board,groups):
        used=set()
        for group in groups:
            values={board[pin] for pin in group.split()}
            if len(values)!=1 or used & values:
                raise ValueError('Short or break in '+group)
            used.update(values)
    output = (['U701.9 U701.10 R712.1 U704.5 R717.1 R714.2 C712.1',
               'U704.6 J703.2 D702.1 C711.1',
               'U701.13 U704.1 TP701.1 R714.1 R716.1',
               'U704.2 R717.2 R718.1 U705.2 R720.1',
               'U705.1 R720.2 R721.1','U704.7 C710.1','U704.9 R719.1',
               'C702.1 R715.2'] if protected else ['J703.2 U701.9 U701.10 R712.1'])
    filtered=protected and 'L701.1' in motor
    if filtered:
        output[0]+=' C717.1 C718.1 C719.1 C720.1'
        output[1:2]=['U704.6 D702.1 D703.1 L701.1 C715.1 C716.1',
                     'J703.2 C711.1 C713.1 C714.1 L701.2 D703.2']
    separate(motor,output+[
        'J701.1 K701.A2 D701.2 U703.2','J701.2 K701.A1 D701.1 R701.2',
        'U703.1 R701.1','U703.4 Q701.1 R702.1','Q701.3 U702.1',
        'J702.1 J703.1 U701.19 U701.20 U702.8 U703.3 Q701.2'+(' U704.8 R718.2 U705.3 R721.2 D702.2 R716.2 R719.2 C710.2 C711.2 C712.2 C702.2' if protected else '')+(' C713.2 C714.2 C715.2 C716.2 C717.2 C718.2 C719.2 C720.2' if filtered else ''),
        'J702.2 K701.11','K701.12','K701.14 U702.5 R702.2'+(' R715.1' if protected else ''),
        'U702.6 U701.1 U701.18','U702.3 U701.17',
        'U701.8 R712.2 R713.1'])
    groups=[]
    for j,k,u,g in [('J801','J802','U801','U803'),('J803','J804','U802','U804')]:
        groups.extend([f'{j}.1 {k}.1 {u}.8 {g}.8',f'{j}.2 {u}.5',
                       f'{u}.6 {g}.5',f'{u}.3 {g}.1',f'{g}.6 {k}.2'])
    separate(start,groups)


def verify(motor,start,*,protected=False):
    m,s=pins(motor),pins(start)
    links=read_links()
    check(m,s,links,protected=protected)
    faults=[(m,'J702.1','J702.2'),(m,'J701.1','J703.1'),
                            (m,'U702.6','U702.5'),(m,'K701.14','K701.12'),
                            (s,'J802.2','U801.6'),(s,'J804.2','U802.5'),
                            (s,'J804.1','J802.1')]
    if protected:
        faults.extend([(m,'J703.2','U701.9'),(m,'U704.1','U704.5'),
                       (m,'U704.2','J703.1'),(m,'C702.1','U702.5'),
                       (m,'U705.1','U705.2'),(m,'D702.1','J703.1')])
    if protected and 'L701.1' in m:
        faults.extend([(m,'L701.2','L701.1'),(m,'D703.2','D703.1'),
                       (m,'C713.1','J703.1'),(m,'C714.2','J703.2'),(m,'C715.1','J703.2'),(m,'C717.1','L701.1')])
    for board,pin,wrong in faults:
        bad={**board,pin:board[wrong]}
        try:
            check(bad if board is m else m,bad if board is s else s,links,protected=protected)
        except ValueError:
            continue
        raise ValueError('Fault missed at '+pin)
    print(f'Verified 14 leads and rejected {len(faults)} polarity, return and protection faults')


def verify_silk(board, positions):
    """Compare the four rotated connector legends and three inline legends to pin 1."""
    import math
    import re

    with positions.open() as f:
        terms={r['Ref']:r for r in csv.DictReader(f) if r['Ref'].startswith('J')}
    audio='J803' in terms
    if set(terms)!=(set('J801 J802 J803 J804'.split()) if audio else set('J701 J702 J703'.split())):
        raise ValueError('Unexpected terminal inventory')
    labels=[(float(x),float(y),t.replace('−','-')) for t,x,y in re.findall(
        r'\(gr_text "([^"]+)"\s*\(at ([\d.]+) ([\d.]+) 0\)\s*\(layer "F.SilkS"\)',board.read_text())]
    failures=[]
    for ref,r in terms.items():
        if r['Package']!='TE_282834-2_Edge' or r['Side']!='top':
            raise ValueError(ref+' changed footprint')
        x,y=float(r['PosX']),-float(r['PosY'])
        rot=math.radians(float(r['Rot']))
        x2,y2=x+2.54*math.cos(rot),y-2.54*math.sin(rot)
        markers=[]
        if audio:
            for a,b,t in labels:
                if abs(a-x)<3 and abs(b-(y+y2)/2)<4 and t in ('-','+'):
                    markers.append((b,t))
            correct='-+' if y<y2 else '+-'
        else:
            for a,b,t in labels:
                if abs(a-(x+x2)/2)<2 and abs(b-y)<5 and t[0] in '+-' and t[-1] in '+-':
                    markers.extend([(0,t[0]),(1,t[-1])])
            correct='-+' if x<x2 else '+-'
        actual=''.join(t for _,t in sorted(markers))
        if actual!=correct:
            failures.append((ref,actual,correct))
    if failures:
        raise ValueError(('Wrong polarity markings',failures))
    print('Polarity matches placement',sorted(terms))
