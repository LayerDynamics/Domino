#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
DOMINO_CHECK_DIR=$(mktemp -d "${DOMINO_CHECK_DIR:?private report directory required}/qt.XXXXXXXX")
export DOMINO_CHECK_DIR
echo "$DOMINO_CHECK_DIR"
cp electronics/DominoP4/qt.circuit.tsx "$DOMINO_CHECK_DIR/"
(cd "$DOMINO_CHECK_DIR" && tsci export qt.circuit.tsx -f circuit-json -o qt.json)
kicad-cli sch export netlist --format kicadxml -o "$DOMINO_CHECK_DIR/system.xml" electronics/DominoP4/DominoP4.kicad_sch
python3 -B - "$DOMINO_CHECK_DIR" <<'PY'
import json, sys, xml.etree.ElementTree as ET
from pathlib import Path
base = Path(sys.argv[1])
data = json.loads((base/'qt.json').read_text())
nets = ET.parse(base/'system.xml').findall('nets/net')
def index(kind):
    return {v[kind+'_id']:v for v in data if v['type']==kind}
parts, ports, pads = map(index, ('source_component','source_port','pcb_port'))
tracks = list(index('pcb_trace').values())
def valid(routes):
    seen = set()
    for track in routes:
        route = track['route']
        if len(route)!=2 or route[0]['x']!=route[1]['x']:
            return False
        a,b = route
        ends = [a['start_pcb_port_id'], b['end_pcb_port_id']]
        if set(ends)!=set(track['connectsTo']):
            return False
        pair=[]
        for key, point in zip(ends,route):
            pad = pads[key]
            port = ports[pad['source_port_id']]
            ref = parts[port['source_component_id']]['name']
            pin = port['pin_number']
            signal = {'V33':'3V3'}.get(port['name'],port['name'])
            matches = [n.get('name') for n in nets if n.find(f"node[@ref='{ref}'][@pin='{pin}']") is not None]
            if matches!=['/Q_'+signal] or (pad['x'],pad['y'])!=(point['x'],point['y']):
                return False
            if abs(point['x']-(pin-2.5)*2.54)>1e-5 or point['y']!={'J1':4,'J2':-4}[ref]:
                return False
            pair.append((ref,signal))
            seen.add((ref,pin))
        if {r for r,_ in pair}!={'J1','J2'} or pair[0][1]!=pair[1][1]:
            return False
    return len(routes)==4 and len(seen)==8
if not valid(tracks) or any(valid(tracks[:i]+tracks[i+1:]) for i in range(4)):
    sys.exit('Breakout routing or disconnected control failed')
from copy import deepcopy
from itertools import combinations
crossed=0
for i,j in combinations(range(len(tracks)),2):
    bad=deepcopy(tracks)
    a,b=bad[i],bad[j]
    a['route'][-1],b['route'][-1]=b['route'][-1],a['route'][-1]
    for t in (a,b):
        t['connectsTo']=[t['route'][0]['start_pcb_port_id'],t['route'][-1]['end_pcb_port_id']]
    if valid(bad):
        sys.exit('Crossed connector pair accepted')
    crossed+=1
print(f'pins_checked=8 tscircuit connector disconnected_rejected=4 crossed_pairs_rejected={crossed}')
PY
mkdir "$DOMINO_CHECK_DIR/connectors.qt"
mv "$DOMINO_CHECK_DIR/system.xml" "$DOMINO_CHECK_DIR/connectors.qt/"
log="$DOMINO_CHECK_DIR/dock.log"
"${FREECAD_CMD:-freecadcmd}" tools/check-sensors.FCMacro >"$log" 2>&1
grep -E 'DONE|lead_lengths|Exception|contacts_checked' "$log"
grep -qx 'DONE sensors dock and vision-j1 modeled branches' "$log"
test "$(grep -c '^sensor trace ' "$log")" -eq 12
grep -q '^QT cables_checked=3 contact_positions=16 ' "$log"
