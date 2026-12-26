"""Verify the standalone Power KiCad XML against the system contract."""
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from itertools import combinations

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from verify import required, endpoint

tree = ET.parse(sys.argv[1])
source = Path(tree.findtext('design/source')).resolve()
if source != here / 'Power.kicad_sch':
    raise ValueError(source)
prefix = 'Power distribution/'
expected = {name[len(prefix):]: pins for name, pins in required.items() if name.startswith(prefix)}
parts = tree.findall('./components/comp')
values = dict(zip('D501 D502 F501 F502 F503 J501 J502 J503 J504 J505'.split(),
                  ['SMBJ15A','SMBJ5.0A','4A MINI','7.5A MINI','2A MINI','12V IN','BUCK VIN','BUCK OUT 5V','ACTUATORS','AUDIO']))
packages = {'D':'Diode_SMD:D_SMB','F':'Fuse:Fuseholder_Blade_Mini_Keystone_3568',
            'J':'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal'}
if len(parts)!=len(values) or {p.get('ref'):p.findtext('value') for p in parts}!=values:
    raise ValueError('Component or rating mismatch')
for p in parts:
    ref=p.get('ref')
    if p.findtext('footprint')!=packages[ref[0]]:
        raise ValueError(ref)
def matches():
    nets=tree.findall('./nets/net')
    return len(nets)==len(expected) and all(
        sorted(endpoint(node) for node in n.findall('node'))==sorted(expected.get(n.get('name').lstrip('/'),{'INVALID'}))
        for n in nets) and {n.get('name').lstrip('/') for n in nets}==set(expected)
if not matches():
    raise ValueError('Power connectivity differs from system')
opens=shorts=0
nets=tree.findall('./nets/net')
for n in nets:
    for node in n.findall('node'):
        n.remove(node)
        if matches():
            raise ValueError('Undetected open '+endpoint(node))
        n.append(node)
        opens+=1
for a,b in combinations(nets,2):
    nodes=b.findall('node')
    for node in nodes:
        b.remove(node)
        a.append(node)
    if matches():
        raise ValueError('Undetected short')
    for node in nodes:
        a.remove(node)
        b.append(node)
    shorts+=1
if not matches():
    raise ValueError('Control restoration failed')
print('P4 POWER',source)
for n in nets:
    print(n.get('name'),*(endpoint(node) for node in n.findall('node')))
print(f'components={len(parts)} nets={len(nets)} opens_detected={opens} shorts_detected={shorts} control_detected=disconnected')
