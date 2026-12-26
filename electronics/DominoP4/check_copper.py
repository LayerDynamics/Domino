"""Run with KiCad's pcbnew Python and kicad-cli on PATH. No project writes."""
import json
import os
import sys
import subprocess
import tempfile
from pathlib import Path

import pcbnew
from verify import required

def drc(path, report, parity=True):
    cmd = ['kicad-cli','pcb','drc','--format','json','-o',str(report)]
    if parity:
        cmd.append('--schematic-parity')
    subprocess.run(cmd+[str(path)],check=True,capture_output=True)
    return json.loads(report.read_text())

def inspect(name, directory):
    target = Path(__file__).resolve().parent/name/(name+'.kicad_pcb')
    board = pcbnew.LoadBoard(str(target))
    print('P4',name.upper(),target)
    prefix = name+' distribution/'
    expected = {key[len(prefix):]:pins for key,pins in required.items() if key.startswith(prefix)}
    actual = {}
    for footprint in board.GetFootprints():
        for pad in footprint.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                continue
            actual.setdefault(pad.GetNetname().lstrip('/'),set()).add(footprint.GetReference()+'.'+pad.GetNumber())
    if actual!=expected or not actual:
        raise ValueError((target,actual,expected))
    result=drc(target,directory/(name+'.json'))
    for net, pins in sorted(actual.items()):
        print(net,' '.join(sorted(pins)))
    print('unconnected='+str(len(result['unconnected_items'])))
    print('drc_errors='+str(sum(v['severity']=='error' for v in result['violations'])))
    print('connected_pads='+str(sum(map(len,actual.values()))))
    if any(result[k] for k in ['unconnected_items','violations','schematic_parity']):
        raise ValueError('DRC or parity findings')
    damaged=directory/(name+'-open.kicad_pcb')
    for net in sorted(actual):
        length=subprocess.check_output([sys.executable,'-B',__file__,name,net,str(damaged)],text=True).strip()
        faults=drc(damaged,directory/'fault.json',False)['unconnected_items']
        if not any('/'+net+']' in item['description'] for f in faults for item in f['items']):
            raise ValueError((net,faults))
        damaged.unlink()
        print(f'control_detected=disconnected {net} after removing {float(length):.2f} mm of copper in a temporary copy')


if __name__=='__main__':
    if len(sys.argv)==4:
        name,net,destination=sys.argv[1:]
        damaged=Path(destination)
        if name not in ('Torso','Head','Power') or damaged.exists() or damaged.name!=name+'-open.kicad_pcb':
            raise ValueError('Unsafe scratch destination')
        target=Path(__file__).resolve().parent/name/(name+'.kicad_pcb')
        variant=pcbnew.LoadBoard(str(target))
        tracks=[t for t in variant.GetTracks() if t.GetNetname()=='/'+net]
        cut=max(tracks,key=lambda t:t.GetLength())
        length=pcbnew.ToMM(cut.GetLength())
        variant.Remove(cut)
        if not pcbnew.SaveBoard(str(damaged),variant):
            raise OSError(damaged)
        print(length)
    else:
        with tempfile.TemporaryDirectory(dir=os.environ['DOMINO_CHECK_DIR']) as tmp:
            for b in ('Torso','Head','Power'):
                inspect(b,Path(tmp))
