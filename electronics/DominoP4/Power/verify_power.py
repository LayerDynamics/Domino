"""Run on the KiCad XML export of the entire P4 project, modules disconnected."""
import csv,sys,itertools
from pathlib import Path
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parent
def read(file):
    with file.open() as stream:
        return [tuple(r[:2]) for r in list(csv.reader(stream))[1:]]
leads=read(root/'harness.csv')
# The modular downstream fixture starts at the FT output. The independent
# installed RC03/Power52 test exercises the protected regulator and motors.
aliases = {"FT.out": "F401.2", "Split.RET_T": "J417.2"}
leads = [(aliases.get(a,a), b) for a,b in leads]
mates=read(root.parent/'mates.csv')
# Use only cable ends downstream of J411 and J13. The older top-level
# functional links must not bridge an absent conductor on this assembly.
downstream=[(a,b) for a,b in mates if a.endswith((".1",".2")) and a.split('.')[0] in {'J412','J405','J407','J409','J205','J204'}]
edges=[]
tree=ET.parse(sys.argv[1])
# Resolve both ends from the native export before adding detachable wires.
# Otherwise the graph can create a terminal simply because it appears in CSV.
def trace_schedule(export):
    nets = {}
    for net in export.findall('nets/net'):
        for node in net.findall('node'):
            contact = node.get('ref') + '.' + node.get('pin')
            if contact in nets:
                raise ValueError(('duplicate contact',contact))
            nets[contact] = net.get('name')
    return [(a,nets[a],b,nets[b]) for a,b in leads+downstream]

traces = trace_schedule(tree)
for a,src,b,dst in traces:
    print('KiCad power connector',a,src,'->',b,dst)
contacts = {pin for pair in leads+downstream for pin in pair}
for contact in sorted(contacts):
    ref,pin = contact.split('.')
    node = tree.find(f"nets/net/node[@ref='{ref}'][@pin='{pin}']")
    node.set('ref','DISCONNECTED')
    try:
        trace_schedule(tree)
    except KeyError as error:
        if error.args != (contact,):
            raise
    else:
        raise ValueError(('undetected disconnected endpoint',contact))
    finally:
        node.set('ref',ref)
if trace_schedule(tree) != traces:
    raise ValueError('Failed to restore exported contacts')
print(f'exported_contacts={len(contacts)} disconnected_detected={len(contacts)} '
      f'distinct_net_pairs={sum(src!=dst for _,src,_,dst in traces)}')
for n in tree.findall('./nets/net'):
    name=n.get('name')
    if name.startswith(('/Power distribution/','/Torso distribution/','/Head distribution/')) or name.split('/')[-1] in {'F2_OUT','F2_RETURN','M1_RTN','M1_VDD','M2_RTN','M2_VDD','M3_RTN','M3_VDD'}:
        pins=[p.get('ref')+'.'+p.get('pin') for p in n.findall('node')]
        edges.extend(zip(pins,pins[1:]))
def groups(links):
    found={}
    for a,b in links:
        group=found.get(a,{a})|found.get(b,{b})
        for v in group:
            found[v]=group
    return set(map(frozenset,found.values()))
# J417–419 are separate contact pairs from the split, shown before the
# shared PSU bus. The three return conductors must remain distinct here.
branches = [
    ("T", "J417", "F401", "J422", "J501", "1", "2"),
    ("M", "J418", "F402", "J420", "J702", "2", "1"),
    ("H", "J419", "F403", "J421", "J801", "2", "1"),
]
expected_parts = {"J423": "From J804"}
field = ["J423.2 J414.1", "J423.1 J414.2 J415.2 J416.2"]
schedule = set()
for branch, inlet, fuse, outlet, board, pos, neg in branches:
    expected_parts.update({inlet: "Split F"+branch, fuse: "F"+branch+" 4A", outlet: "To "+board})
    field.extend([f"{inlet}.1 {fuse}.1", f"{fuse}.2 {outlet}.{pos}", f"{inlet}.2 {outlet}.{neg}"])
    schedule.update([(f"Split.POS_{branch}", f"F{branch}.in"),
                     (f"F{branch}.out", f"{board}.{pos}"),
                     (f"Split.RET_{branch}", f"{board}.{neg}")])
feed = read(root/"HeadFeed/harness.csv")
if len(feed) != len(schedule) or set(feed) != schedule:
    raise ValueError("Three-branch harness polarity or endpoints changed")
active = read(root/"Power52.csv")
required = {edge for edge in schedule if edge[1].startswith(("J702.", "J801."))}
required.update([("J804.2","J414.1"), ("J804.1","J414.2"),
                 ("J502.1","J803.2"), ("J502.2","J803.1")])
selected = [edge for edge in active if edge[1].startswith(("J702.","J801.","J414.","J803."))]
if set(selected) != required or len(selected) != len(required):
    raise ValueError("Power52 branch or regulator connection changed")
for ref, value in expected_parts.items():
    if tree.findtext(f"components/comp[@ref='{ref}']/value") != value:
        raise ValueError(("wrong branch component",ref,value))
if tree.find("components/comp[@ref='J413']") is not None:
    raise ValueError("Obsolete barrel jack still present")
watched = set(" ".join(field).split())
field_edges = []
for net in tree.findall("nets/net"):
    pins = [pin.get("ref")+"."+pin.get("pin") for pin in net.findall("node")]
    if watched.intersection(pins):
        field_edges.extend((pins[0], pin) for pin in pins)
fixed = [(row.split()[0], pin) for row in field for pin in row.split()]
faults = 0
for state in itertools.product((False,True), repeat=3):
    closed = [(row[2]+".1",row[2]+".2") for row,on in zip(branches,state) if on]
    expected = groups(fixed + closed)
    if groups(field_edges + closed) != expected:
        raise ValueError(("wrong field topology",state,groups(field_edges+closed)^expected))
    for (_, inlet, fuse, outlet, _, pos, neg),on in zip(branches,state):
        a,b = outlet+"."+pos, outlet+"."+neg
        swap = {a:b,b:a}
        variants = [
            [(x,y) for x,y in field_edges if a not in (x,y)],
            [(swap.get(x,x),swap.get(y,y)) for x,y in field_edges],
            field_edges+[(a,b)],
        ]
        faults_to_try = [bad+closed for bad in variants]
        if on:
            faults_to_try.append(field_edges + [pair for pair in closed if pair[0] != fuse+".1"])
        else:
            faults_to_try.append(field_edges + closed + [(inlet+".1",a)])
        for bad in faults_to_try:
            if groups(bad) == expected:
                raise ValueError(("missed branch fault",fuse,state))
            faults += 1
print(f"Split FT/FM/FH fuse_states=8 open/reverse/short/bypass_or_blown_detected={faults}")
print("Separate downstream distribution fixture with regulator enabled")
segments=['F401.2 J501.1 F501.1','F501.2 D501.1 J502.1 J414.1',
          'J415.1 J503.1 F502.1 F503.1','F502.2 J504.1 J411.1 J412.2 J101.2 J102.2 J103.2 J104.2 J405.2 J407.2 J409.2 J406.2 J408.2 J410.2',
          'F503.2 J505.1 J13.1 J205.1 J204.1 J8.1','J417.2 J501.2 J502.2 D501.2 J414.2',
          'J415.2 J503.2 J504.2 J505.2 J13.2 J205.2 J204.2 J8.2 J411.2 J412.1 J101.1 J102.1 J103.1 J104.1 J405.1 J407.1 J409.1 J406.1 J408.1 J410.1']
probe=set(' '.join(segments).split())
states=opens=reversals=shorts=0
if len(leads)!=10 or len(downstream)!=12:raise ValueError("Unexpected power harness size")
for state in itertools.product([0,1],repeat=3):
    bridges=[(f'F50{i}.1',f'F50{i}.2') for i,on in enumerate(state,1) if on]
    want=groups([(s.split()[0],p) for s in segments for p in s.split()]+bridges)
    states+=1
    def matches(wires,links=downstream):
        return {g&probe for g in groups(edges+links+wires+bridges) if g&probe}==want
    if not matches(leads):raise ValueError(('path fault',state))
    for i in range(len(leads)):
        if matches(leads[:i]+leads[i+1:]):raise ValueError(('undetected open',i))
        opens+=1
    for i in range(len(downstream)):
        if matches(leads,downstream[:i]+downstream[i+1:]):raise ValueError(('downstream open',downstream[i]))
        opens+=1
    for i in range(0,len(downstream),2):
        swapped=downstream[:]
        a,b=downstream[i:i+2]
        if a[0].split('.')[0]!=b[0].split('.')[0]:
            raise ValueError(('non-paired connector',a,b))
        swapped[i:i+2]=[(a[0],b[1]),(b[0],a[1])]
        if matches(leads,swapped):raise ValueError(('undetected downstream reversal',a,b))
        reversals+=1
    for i in range(0,len(leads),2):
        swapped=leads[:]
        a,b=leads[i:i+2]
        swapped[i:i+2]=[(a[0],b[1]),(b[0],a[1])]
        if matches(swapped):raise ValueError(('undetected reversal',i))
        reversals+=1
    for a,b in [('J501.1','J503.1'),('J503.1','J503.2'),('J501.2','J503.2')]:
        if matches(leads+[(a,b)]):raise ValueError(('undetected short',a,b))
        shorts+=1
print(f'P4 power connector check fuse_states={states} conductors={len(leads)+len(downstream)} opens_detected={opens} reversals_detected={reversals} shorts_detected={shorts} control_detected=disconnected')
