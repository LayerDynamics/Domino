#!/usr/bin/env python3
"""Reproduce Option A DC and transient screens. Always keep physical acceptance separate.

Run python3 -B tools/p4-option-power.py --out ~/.domino/power
Requires KiCad CLI and ngspice. No hardware access or schematic changes.
References:
https://docs.arduino.cc/resources/datasheets/ABX00162-ABX00173-datasheet.pdf pp 10-11
https://www.waveshare.com/wiki/5-DSI-TOUCH-A (maximum current unspecified)
https://www.analog.com/en/products/MAX98357A.html
https://www.ti.com/lit/ds/symlink/iso6540.pdf pp 3,6
https://www.meanwell.com/Upload/PDF/gst120a/gst120a-spec.pdf
See electronics/DominoP4/Power/HeadFeed/README.md and electronics/spice/README.md
for conductor, efficiency, contact, load and regulator model assumptions.
"""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import re
import runpy
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / 'electronics/DominoP4'
FEED = HW / 'Power/HeadFeed'
HF = runpy.run_path(str(FEED / 'check_feed.py'))
FLOOR = 12 * .95 - .120 / 2  # 11.34 V sensitivity at ripple trough
MATE_A = 7.5  # conservative combined ceiling pending connector confirmation


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def export(out, name, sch=None):
    sch = sch or HW / name / f'{name}.kicad_sch'
    before = sha256(sch.read_bytes()).hexdigest()
    netlist = out / f'{name}.xml'
    with (out / f'{name}.log').open('xb') as log:
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',
                        netlist,sch], stdout=log,stderr=subprocess.STDOUT,check=True)
    require(before == sha256(sch.read_bytes()).hexdigest(), 'Schematic changed during export')
    print(name, 'schematic SHA256', before)
    doc = ET.parse(netlist)
    pins = {}
    for net in doc.findall('nets/net'):
        for p in net.findall('node'):
            pin = f"{p.get('ref')}.{p.get('pin')}"
            require(pin not in pins, f'Duplicate pin {pin}')
            pins[pin] = net.get('name').lstrip('/')
    return pins, {c.get('ref'):c.findtext('value') for c in doc.findall('components/comp')}


def branch(pins, values):
    require(values['F501']=='4A MINI' and values['F503']=='2A MINI','Fuse selection changed')
    for contacts in [('J501.1','F501.1'),('F501.2','J502.1'),('J501.2','J502.2'),
                     ('J503.1','F503.1'),('F503.2','J505.1'),('J503.2','J505.2')]:
        require(pins[contacts[0]] == pins[contacts[1]], f'Open or swapped {contacts}')
    require(len({pins[k] for k in ('J501.1','J502.1','J501.2','J503.1','J505.1','J505.2')})==6,
            'Bypassed protection, merged supply or incorrect common')
    require({k for k,v in pins.items() if v==pins['J505.1']}=={'F503.2','J505.1'},
            'Unexpected load on fused audio')


def amp(pins):
    require(pins['J205.1']==pins['J204.1'] and pins['J205.2']==pins['J204.2'] and
            pins['J205.1']!=pins['J205.2'], 'Audio input and amplifier supply mismatch')
    require(pins['J205.2']!=pins['J201.2'], 'Parallel return via J201.2 and J205.2')
    require(pins['J205.1']!=pins['J201.1'], 'Microphone supply tied to amplifier')
    require(all(pins[f'J20{i}.2']==pins['J201.2'] for i in (2,3)), 'Microphone return')


def rejected(test,*args):
    try:
        test(*args)
    except ValueError:
        return
    raise RuntimeError(f'Missed injected fault in {test.__name__}')


def screen(v, torso_w, head_w, resistance):
    require(0 < resistance <= HF['MAX_PAIR_OHM'], 'new hot pair outside allocation')
    ti,tv = HF['load'](v,torso_w,resistance)
    hi,hv = HF['load'](v,head_w,resistance)
    require(min(ti,hi)>0 and max(ti,hi)<HF['FUSE_A'], 'Branch over allocation')
    require(ti+hi<=min(HF['SOURCE_A'],MATE_A), 'Source or mate overloaded')
    require(tv>=10.8 and 10.8<=hv<=24, 'Branch voltage outside project limits')
    return ti,tv,hi,hv


def connector_keying(footprints):
    # The only repeated mating interface permitted here is the two 1.8 V microphones.
    mic = 'JST_GH_BM05B-GHS-TBT_1x05-1MP_P1.25mm_Vertical'
    expected = {
        'J201': 'JST_PH_B6B-PH-K_1x06_P2.00mm_Vertical',
        'J202': mic, 'J203': mic,
        'J204': 'JST_PH_B5B-PH-K_1x05_P2.00mm_Vertical',
        'J205': 'JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical',
        'J208': 'JST_SH_BM04B-SRSS-TB_1x04-1MP_P1.00mm_Vertical',
        'J209': 'JST_SH_BM02B-SRSS-TB_1x02-1MP_P1.00mm_Vertical',
        'J207': 'XT30PW-F_1x02_Edge',
    }
    for ref, part in expected.items():
        require(footprints.get(ref) == ('Connector_Domino:' if ref == 'J207' else 'Connector_JST:') + part, f'Unsafe or unreviewed mate at {ref}')
    require(footprints.get('J206') == 'Head:TE_282834-2_Edge', 'Unreviewed 12 V input')


def keyed_bom(parts, population, footprints):
    """Check design choices only. No head connector is released for purchase."""
    connector_keying(footprints)
    expected = {
        'J201': ('JST', 'B6B-PH-K-S', 'PHR-6'),
        'J202': ('JST', 'BM05B-GHS-TBT', 'GHR-05V-S'),
        'J203': ('JST', 'BM05B-GHS-TBT', 'GHR-05V-S'),
        'J204': ('JST', 'B5B-PH-K-S', 'PHR-5'),
        'J205': ('JST', 'B2B-PH-K-S', 'PHR-2'),
        'J206': ('TE Connectivity', '282834-2', 'Screw clamp'),
        'J208': ('JST', 'BM04B-SRSS-TB', 'SHR-04V-S'),
        'J209': ('JST', 'BM02B-SRSS-TB', 'SHR-02V-S'),
        'J207': ('AMASS', 'XT30PW-F', '3802-0102-0150 male contact'),
    }
    seen = set()
    for row in parts:
        refs = row['References'].split()
        if not set(refs).intersection(expected) and row.get('Variant') != 'HeadAKeyed':
            continue
        require(row.get('Variant') == 'HeadAKeyed' and row.get('Release') == 'HOLD',
                f'Wrong variant or release at {refs}')
        require(row['Qty'] == str(len(refs)) and refs, f'Invalid connector quantity at {refs}')
        for ref in refs:
            actual = row['Manufacturer'], row['Part'], row.get('Mate')
            require(ref not in seen and expected.get(ref) == actual,
                    f'Duplicate or unsafe connector {ref} {actual}')
            seen.add(ref)
    require(seen == set(expected), f'Missing keyed connectors {set(expected)-seen}')
    for ref in expected:
        matches = [r['Footprint'] for r in population if r['Refs'] == ref]
        require(matches == [footprints[ref]], f'Keyed population mismatch at {ref}')


def candidate(h, values):
    require('282834-2' in values.get('J206',''), 'Expected screw-clamp input J206')
    require('ISO6540F' in values.get('U201',''), 'Expected ISO6540F at U201')
    for ref, value in {'R207':'100k 0.1%', 'R208':'100k 0.1%', 'R209':'2.2k',
                       'R210':'2.2k', 'U202':'INA500CIDCKR','U203':'INA500CIDCKR',
                       'C206':'100n','C207':'100n','C208':'10n','C209':'10n'}.items():
        require(values.get(ref)==value, f'Bad sensor component {ref}')
    sense = {
        'HS_P':'R207.2 U202.1', 'HS_N':'R208.2 U202.3',
        'PS_N':'J209.1 U203.3', 'PS_P':'J209.2 U203.1',
        'BUF0':'U202.4 R209.1', 'BUF1':'U203.4 R210.1',
        'ADC_3V3':'J208.2 U202.6 U203.6 C206.1 C207.1',
        'ADC_GND':'J208.1 U202.2 U202.5 U203.2 U203.5 C206.2 C207.2 C208.2 C209.2',
        'ADC_A0':'J208.3 R209.2 C208.1', 'ADC_A1':'J208.4 R210.2 C209.1'}
    for name, pins in sense.items():
        require(set(pins.split())=={k for k,v in h.items() if v==name}, f'Sense wiring {name}')
    rails = {
        'VIN_RETURN': ['J206.1','J207.1','R208.1','TP202.1'],
        'HF01_12V': ['J206.2','J207.2','R207.1','TP201.1'],
        'MIC_GND': ['J201.2','J202.2','J203.2','U201.2','U201.6','U201.8'],
        'MIC_V': ['J201.1','J202.1','J203.1','U201.1'],
        'AUDIO_5V': ['J204.1','J205.1','U201.10','U201.16'],
        'AUDIO_RETURN': ['J204.2','J205.2','U201.9','U201.15'],
    }
    rails.update({
        'BIT_CLK': ['J201.3','U201.3'],
        'FRAME_CLK': ['J201.5','U201.4'],
        'CAPTURE': ['J201.4','J202.4','J203.4'],
        'PLAYBACK': ['J201.6','U201.5'],
        'SPK_CLK': ['U201.14','R203.1'],
        'SPK_WS': ['U201.13','R206.1'],
        'SPK_DATA': ['U201.12','J204.5'],
    })
    for name, pins in rails.items():
        require(all(h.get(k)==name for k in pins), f'Missing or miswired {name} {pins}')
        if name in ('HF01_12V','VIN_RETURN'):
            require(set(pins)=={k for k,v in h.items() if v==name}, f'Unexpected load on {name}')
    # A shared net on either side of the isolator defeats isolation.
    for index in range(1,9):
        for other in range(9,17):
            net = h.get(f'U201.{index}')
            require(not net or net!=h.get(f'U201.{other}'), 'Conductive bypass across U201')


def panel(v, drop, load, loop):
    delivered = v-drop-load*loop
    require(4.75<=delivered<=5.30, f'{delivered:.3f} V outside panel range')
    return delivered


def spice(out, step):
    """Replay maintained stress case with FH trough and hot resistance."""
    deck = (ROOT/'electronics/spice/stack.cir').read_text()
    for old,new in [('Vadapter adapter 0 12',f'Vadapter adapter 0 {FLOOR}'),
                    ('Rlead adapter J501 50m',f'Rlead adapter J501 {HF["MAX_PAIR_OHM"]}'),
                    ('.tran 2u 60m',f'.tran {step}u 60m')]:
        require(deck.splitlines().count(old)==1, f'Stack model changed at {old}')
        deck=deck.replace(old,new)
    path=out/f'hf01-{step}us.cir'
    path.write_text(deck)
    log=path.with_suffix('.log')
    with log.open('xb') as stream:
        subprocess.run(['ngspice','-n','-b',path],cwd=out,stdout=stream,
                       stderr=subprocess.STDOUT,check=True)
    raw=log.read_text(errors='replace')
    require(not re.search(r'(?im)\b(?:error|fatal|failed|fail|aborted)\b',raw),'Check '+str(log))
    def measurements(name,count=3):
        entries=[float(x) for x in re.findall(rf'(?m)^\s*{name}\s*=\s*([-+0-9.eE]+)',raw)]
        require(len(entries)==count, f'Incomplete {name} response')
        return entries
    require(abs(measurements('dead_audio',1)[0])<=1e-6,'Backfeed at J205 with adapter removed')
    require(2.5<=measurements('independent_audio',1)[0]<=5.5, 'Relay inhibited audio')
    motor, audio = measurements('vservo'), measurements('vaudio')
    peak=max(measurements('input_peak'))
    start=max(measurements('startup_peak'))
    print(f'{step} us, 5/20/100 mOhm relay. Motor V {motor}, audio V {audio}, '
          f'torso stress peak {peak:.3f} A, idealized startup {start:.3f} A.')
    return min(motor),min(audio),max(audio),peak,start


def main(out, head):
    problems=[]
    HF['check'](rows(FEED/'harness.csv'))
    harness=rows(HW/'Power/harness.csv')
    # Here J13 is the loose PHR-2 *cable mate* of Head J205, never carrier J13.
    for pin in ('1','2'):
        require([r['to'] for r in harness if r['from']=='J505.'+pin]==['J13.'+pin],
                'Audio cable continuity')
    p,values=export(out,'Power')
    h,head_values=export(out,'Head',head or HW/'Head/OptionA/HeadAKeyed.kicad_sch')
    branch(p,values)
    rejected(branch,dict(p,**{'J505.1':p['J503.1']}),values)
    rejected(branch,dict(p,**{'J505.2':p['J501.2']}),values)
    rejected(branch,p,dict(values,F503='4A MINI'))
    try:
        amp(h)
    except ValueError as err:
        problems.append(str(err))
    else:
        rejected(amp,{**h,'J205.1':h['J205.2']})
        rejected(amp,{**h,'J201.2':h['J205.2']})
        print('Audio reversal and parallel return controls rejected.')
    try:
        candidate(h,head_values)
        fp = {c.get('ref'): c.findtext('footprint')
              for c in ET.parse(out/'Head.xml').findall('components/comp')}
        keyed_bom(rows(HW/'BOM.csv'), rows(HW/'Head/OptionA/HeadAKeyed.csv'), fp)
        print('HeadAKeyed BOM passed. Nine connector selections on procurement hold.')
        for target, source in [('J202','J204'),('J203','J204'),('J204','J202'),('J207','J205')]:
            rejected(connector_keying, {**fp, target: fp[source]})
        print('Nine connector selections matched. Four wrong-mate substitutions rejected.')
    except ValueError as err:
        problems.append(str(err))
    else:
        for fault in [{'J208.3':'ADC_A1'}, {'U203.3':'ADC_GND'}, {'J206.2':'VIN_RETURN'},{'J207.1':None},{'J205.1':'HF01_12V'},
                      {'U201.2':'AUDIO_RETURN'},{'U201.14':h['U201.3']}]:
            rejected(candidate,{**h,**fault},head_values)
        print('J206/J207 and U201 static supply pinout matched. Seven injected faults rejected.')
    print('J505 via PHR-2 to J205, 2 A F503 design. Continuity and fuse clearing unmeasured.')
    print('Previous 25 W head allocation at 90% used as a stress envelope, not measured demand.')
    for v in (FLOOR,11.4,12,12.6):
        ti,tv,hi,hv=screen(v,HF['TORSO_W'],HF['HEAD_W'],HF['MAX_PAIR_OHM'])
        print(f'{v:.2f} V torso {ti:.3f} A {tv:.3f} V, head {hi:.3f} A {hv:.3f} V, '
              f'combined {ti+hi:.3f} A, adapter margin {HF["SOURCE_A"]-ti-hi:.3f} A, '
              f'mate margin {MATE_A-ti-hi:.3f} A')
    rejected(screen,FLOOR,HF['TORSO_W'],HF['HEAD_W'],.18)
    rejected(screen,FLOOR,HF['TORSO_W'],50,.12)
    print('Three F503 and two source-budget controls rejected.')
    for amps,drop in ((1,.35),(1.5,.37),(2,.39)):
        rejected(panel,5,drop,.5,0)
        print(f'JSPI1 sensitivity at {amps:g} A system load and assumed 5 V buck, '
              f'{5-drop:.3f} V before leads, shortfall {4.75-(5-drop):.3f} V.')
    # Requirement allocation only. No regulator performance is assumed verified.
    print('Dedicated 5 V ±2% design target at 0.5 A typical and 120 mOhm hypothetical '
          f'loop yields {panel(4.9,0,.5,.12):.3f} V low, '
          f'{panel(5.1,0,0,.12):.3f} V high at no load.')
    rejected(panel,4.9,0,1.5,.12)
    rejected(panel,5.31,0,0,0)
    problems.append('Verify protected panel branch, sequencing, peak current and endpoint waveform.')
    problems.append('FH feeds Startup51 J801. Qualify the switched J802 branch, J206, J207 and VIN harness.')
    problems.append('Measure actual VIN, return-open faults, service backfeed and fuse coordination.')
    print('Historical shared-drive stress replay. The installed motor uses FM.')
    coarse=spice(out,2)
    fine=spice(out,1)
    print(f'Motor and audio minima timestep differences {abs(coarse[0]-fine[0]):.6f} V '
          f'and {abs(coarse[1]-fine[1]):.6f} V.')
    if min(coarse[0],fine[0])<4.85:
        print('Historical shared-drive path misses 4.850 V under simultaneous stress.')
    if min(coarse[1],fine[1])<2.5 or max(coarse[2],fine[2])>5.5:
        problems.append('Amplifier minimum outside MAX98357A supply range.')
    worst=max(coarse[3],fine[3])
    head_i,_=HF['load'](FLOOR,HF['HEAD_W'],HF['MAX_PAIR_OHM'])
    print(f'Torso peak + steady head envelope {worst+head_i:.3f} A, '
          f'adapter reserve {HF["SOURCE_A"]-worst-head_i:.3f} A excluding startup.')
    if worst>=HF['FUSE_A'] or worst+head_i>min(HF['SOURCE_A'],MATE_A):
        print('Historical shared-drive branch exceeds envelope under stress.')
    if max(coarse[4],fine[4])>HF['SOURCE_A']:
        problems.append('Idealized startup exceeds source rating. Measure real inrush and foldback.')
    # Require the new architecture to pass its independent demand screen.
    runpy.run_path(str(Path(__file__).with_name('p4-power54-rails.py')))['overload'](out)
    return problems


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--head',type=Path,help='Override Head schematic for isolated candidate testing')
    args=cli.parse_args()
    base=args.out.expanduser().resolve()
    require(base.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()) and not base.is_relative_to(ROOT),
            'Choose a private output path under ~/.domino outside the checkout')
    base.mkdir(parents=True,exist_ok=True)
    destination=Path(tempfile.mkdtemp(prefix='option-a-',dir=base))
    print('Run directory', destination)
    failures=main(destination,args.head)
    for failure in failures:
        print('OPEN',failure)
    print('Engineering screen only. Physical qualification outstanding. Keep power off.')
    raise SystemExit(int(bool(failures)))
