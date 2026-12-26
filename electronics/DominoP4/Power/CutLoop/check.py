"""Verify native station CAD and simulate stable ideal contact states."""
import csv
import itertools
import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

base = Path(__file__).resolve().parent
work = Path(sys.argv[1]).resolve()
sch = base / 'CutLoop.kicad_sch'
pcb = base / 'CutLoop.kicad_pcb'


def run(args, source, file):
    report = work / file
    subprocess.run(['kicad-cli', *args.split(), '-o', report, source], check=True, capture_output=True)
    return report


def require(test, name):
    if not test:
        raise ValueError(name)


xml = ET.parse(run('sch export netlist --format kicadxml', sch, 'CutLoop.xml'))
erc = json.loads(run('sch erc --format json', sch, 'cut.erc.json').read_text())
drc = json.loads(run('pcb drc --refill-zones --schematic-parity --format json', pcb, 'cut.drc.json').read_text())
require(not any(sheet['violations'] for sheet in erc['sheets']), 'ERC')
require(not drc['violations'] and not drc['schematic_parity'] and not drc['unconnected_items'], 'DRC')
nets = {}
for net in xml.findall('nets/net'):
    for node in net.findall('node'):
        key = node.attrib['ref'] + '.' + node.attrib['pin']
        require(key not in nets, key)
        nets[key] = net.attrib['name'].removeprefix('/')
for ref, spec in {
    'J601': 'RTN IN5', 'J602': 'RTN CUT5', 'J603': 'LOOP_A LOOP_B',
    'J604': 'FUSED PERMIT', 'J605': 'PERMIT READY', 'J606': 'ARMED RUN',
    'F601': 'IN5 FUSED', 'D601': 'RUN RTN', 'D602': 'RUN RTN', 'D603': 'READY RTN', 'D604': 'CUT5 RTN',
    'K601': 'IN5 NC CUT5 RUN RTN',
    'K602': 'RUN NC PERMIT RUN LOOP_B LOOP_A NC RTN',
    'K603': 'READY NC PERMIT READY ARMED PERMIT NC RTN'
}.items():
    ids = ('A1 12 11 14 24 21 22 A2'.split() if ref in ('K602', 'K603') else '11 12 14 A1 A2'.split() if ref == 'K601' else '1 2 3 4 5'.split())
    for pin, expected in zip(ids, spec.split()):
        actual = nets[ref + '.' + pin]
        require(actual == expected if expected != 'NC' else actual.startswith('unconnected-'), (ref,pin))
require(len(nets) == 43, 'unexpected station population')
with (base / 'panel.csv').open() as file:
    panel = {row['panel']: row['station'] for row in csv.DictReader(file)}
require(set(panel.values()) == {f'J60{j}.{p}' for j in (4,5,6) for p in (1,2)}, 'panel contacts')
for pin, board in panel.items():
    nets[pin] = nets[board]

# The three relays are separate physical devices. Recompute coil power through
# the exported nets and closed contacts until all relay positions settle.
OFF = (False, False, False)
RUN = (True, True)
IDLE = (False, False)
coils = [('K601.A1', 'K601.A2'), ('K602.A1', 'K602.A2'), ('K603.A1', 'K603.A2')]


def settle(state, *, supply=True, stop=False, reset=False, fault=None):
    for _ in range(10):
        motor, hold, ready = state
        links = [(True, 'F601.1', 'F601.2'), (not stop, 'S601.1', 'S601.2'),
                 (not reset, 'S602.1', 'S602.2'), (reset, 'S602.3', 'S602.4'),
                 (motor, 'K601.11', 'K601.14'), (hold, 'K602.11', 'K602.14'),
                 (hold, 'K602.21', 'K602.24'), (ready, 'K603.11', 'K603.14'),
                 (ready, 'K603.21', 'K603.24')]
        groups = {n: {n} for n in nets.values()}
        for closed, a, b in links:
            if (closed and fault != 'open:' + a) or fault == 'weld:' + a:
                merged = groups[nets[a]] | groups[nets[b]]
                for n in merged:
                    groups[n] = merged
        hot = groups[nets['J601.2']] if supply else set()
        require('RTN' not in hot and not hot.intersection({'LOOP_A','LOOP_B'}), 'short')
        new = tuple(nets[pos] in hot and nets[neg] == 'RTN' and fault != 'open:' + pos
                    for pos, neg in coils)
        if new == state:
            return new, (nets['J602.2'] in hot, nets['J603.1'] in groups[nets['J603.2']])
        state = new
    raise ValueError('logic did not settle')


ready, output = settle(OFF)
require(output == IDLE, 'release alone')
on, output = settle(ready, reset=True)
require(output == RUN and settle(on)[1] == RUN, 'manual seal')
for cause in ({'stop': True}, {'supply': False}, {'fault': 'open:S601.1'}, {'fault': 'open:F601.1'}):
    dropped, output = settle(on, **cause)
    require(output == IDLE and dropped == OFF, cause)
    held, output = settle(dropped, reset=True)
    require(output == IDLE and held == OFF, 'held reset bypass')
    released, output = settle(held)
    require(output == IDLE and settle(released, reset=True)[1] == RUN, 'rearm')
for state in itertools.product([False, True], repeat=3):
    for reset in (True, False):
        require(settle(state, reset=reset, stop=True) == (OFF, IDLE), 'stop priority')
# These are expected unsafe single faults, not a functional safety rating.
for fault, start, stop, expected in [
    ('weld:K601.11', on, True, (True, False)), ('weld:K602.21', on, True, (False, True)),
    ('weld:K602.11', OFF, False, RUN), ('weld:S602.3', OFF, False, RUN),
    ('weld:S601.1', on, True, RUN), ('open:K601.A1', on, False, (False, True)),
    ('open:K602.A1', on, False, IDLE), ('open:K603.A1', OFF, False, IDLE)]:
    require(settle(start, stop=stop, fault=fault)[1] == expected, fault)
require(settle(OFF, reset=True, fault='weld:K603.21')[1] == RUN, 'defeated held reset')
print('CutLoop')
print('connected_pads=' + str(sum(not n.startswith('unconnected-') for p,n in nets.items() if not p.startswith('S'))))
print('unconnected=' + str(len(drc['unconnected_items'])))
print('drc_errors=' + str(len(drc['violations'])))
print('held_reset=blocked control_detected=weld single_fault_cases=9 stop_combinations=16')
