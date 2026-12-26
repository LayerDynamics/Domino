"""Reproduce the electrical P51 study without changing the installed configuration."""
import csv
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
POWER = ROOT / 'electronics/DominoP4/Power'
CLI = shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'


def rows(name):
    with (POWER / name).open() as f:
        return list(csv.DictReader(f))


def interfaces(out):
    for filename, source, dest in [('harness.csv','J502.1','J414.1'),
                                   ('rc03-legacy.csv','RC.J10.1','J101.1'),
                                   ('rc03-legacy.csv','RC.J10.2','J101.2')]:
        if [r['from'] for r in rows(filename) if r['to']==dest] != [source]:
            raise ValueError(f'Review superseded supply to {dest}')
    # Check current board pins before exporting any connection list.
    boards = runpy.run_path(str(ROOT/'tools/p4_power52_links.py'))
    for name in ('Motor51', 'Startup51'):
        src = POWER/name/(name+'.kicad_sch')
        subprocess.run([CLI,'sch','export','netlist','--format','kicadxml',
                        '-o',out/(name+'.xml'),src],check=True)
    boards['verify'](out/'Motor51.xml',out/'Startup51.xml',protected=True)
    panel = runpy.run_path(str(POWER/'Panel51/check.py'))
    panel['circuit'](rows('Panel51/circuit.csv'),rows('Panel51/harness.csv'))
    # Preserve the original motor and audio study checks independently.
    # Their internal component connections are not field wiring.

    links = []
    for name, removed in [('HeadFeed/harness.csv', {'J801.1','J801.2'}),
                          ('harness.csv', {'J501.1','J501.2','J414.1'}),
                          ('rc03-legacy.csv', {'J101.1','J101.2'}),
                          ('Power51.csv', set()),('Panel51/harness.csv',set())]:
        original = rows(name)
        if name=='HeadFeed/harness.csv':
            assert {r['to']:r['from'] for r in original if r['to'] in removed}=={'J801.1':'Split.RET_H','J801.2':'FH.out'}
        if not removed.issubset({r['to'] for r in original}):
            raise ValueError('Baseline changed in '+name)
        links.extend((r['from'],r['to']) for r in original if r['to'] not in removed)
    sources = {dest:src for src,dest in links}
    if len(sources)!=len(links):
        raise ValueError('Duplicate supply or return')
    required = {'J501.1':'FT.out','J501.2':'Split.RET_T','J105.2':'RC.J8.2',
                'J801.2':'FH.out','J801.1':'Split.RET_H','S51.common':'J802.2',
                'S52.common':'J802.1','U802.5':'J502.1',
                'J414.1':'U802.6','J414.2':'J502.2','K701.COM':'J502.1',
                'U702.5':'K701.NO','U701.VIN':'U702.6','U701.PGND':'J502.2',
                'J101.1':'U701.PGND','J101.2':'U701.VOUT','K701.A1':'RC.J10.2',
                'K701.A2':'RC.J10.1','D701.K':'K701.A1','D701.A':'K701.A2'}
    if not required.items() <= sources.items() or any(
            pin in ('J105.1','RC.J8.1') for link in links for pin in link):
        raise ValueError('Unsafe P51 supply or parallel return')
    branches = [(r['ref'],r['input'],r['output'],r['reference'],r['part'])
                for r in rows('Startup51/branches.csv')]
    expected = [('U801','FH.out','S51.common','Split.RET_H'),
                ('U802','J502.1','J414.1','J502.2'),
                ('U702','K701.NO','motorvin','Split.RET_M')]
    if sorted(branches) != sorted((*b,'TPS259470LRPWR') for b in expected):
        raise ValueError('Incorrect startup branch topology')

    # Replace the old branch-level model with actual external terminals.
    historical = {(r['from'],r['to']) for r in rows('Power51.csv')}
    historical.add(('J502.2','J414.2'))
    baseline = {(r['from'],r['to']) for r in rows('rc03-legacy.csv')
                if not r['from'].startswith('RC.J10.')}
    active = [(r['from'],r['to']) for r in rows('rc03.csv')]
    if set(active) != baseline or len(active) != len(baseline):
        raise ValueError('Incorrect RC03 command, TTL or feedback wiring')
    current = [pair for pair in links if pair not in historical | baseline] + active
    current.extend(pair for pair in boards['read_links']() if pair not in panel['HEAD'] and pair not in current)
    if len({dst for _,dst in current}) != len(current):
        raise ValueError('Duplicate current supply or return')
    with (out/'connections.csv').open('w') as f:
        csv.writer(f).writerows([('from','to'),*current])
    print('Current head path J801 to J802 via U801 and U803 verified',flush=True)


def schematic(out):
    src = POWER / 'Panel51/Panel51.kicad_sch'
    xml = out / 'panel.xml'
    subprocess.run([CLI,'sch','erc','--exit-code-violations','-o',out/'erc.rpt',src],check=True)
    subprocess.run([CLI,'sch','export','netlist','--format','kicadxml','-o',xml,src],check=True)
    doc = ET.parse(xml)
    parts = rows('Panel51/circuit.csv')
    values = {c.get('ref'):c.findtext('value') for c in doc.findall('./components/comp')}
    if values != {r['ref']:r['part'] for r in parts}:
        raise ValueError('Native part values differ')
    expected = {(r['ref'],p):n for r in parts for pair in r['nodes'].split()
                for p,n in [pair.split(':')]}
    actual = {}
    for net in doc.findall('./nets/net'):
        nodes = net.findall('node')
        name = net.get('name').lstrip('/')
        if name.startswith('unconnected-') and len(nodes)==1 and 'no_connect' in nodes[0].get('pintype',''):
            name = 'NC'
        for node in nodes:
            key = node.get('ref'),node.get('pin')
            if key in actual:
                raise ValueError(key)
            actual[key] = name
    if expected != actual:
        raise ValueError(expected.items() ^ actual.items())
    head = runpy.run_path(str(ROOT/'tools/p4-option-power.py'))
    h, values_h = head['export'](out,'Head',POWER.parent/'Head/OptionA/HeadAKeyed.kicad_sch')
    head['candidate'](h,values_h)
    sensor, sensor_values = head['export'](out,'CT155',POWER.parent/'Head/OptionA/CT155/CT155.kicad_sch')
    monitor(sensor, sensor_values)
    print('Native parity',len(values),'parts',len(actual),'pins',flush=True)


def monitor(sensor, sensor_values):
    """Check the exact netlist and external connections together."""
    expected_links = {
        ('J53.1','J209.1','PS_N','SensePanelA'),
        ('J53.2','J209.2','PS_P','SensePanelB'),
        ('J208.1','JANALOG.6','ADC_GND','SenseLead0'),
        ('J208.2','JANALOG.2','ADC_3V3','SenseLead1'),
        ('J208.3','JANALOG.9','ADC_A0','SenseLead2'),
        ('J208.4','JANALOG.10','ADC_A1','SenseLead3')}
    if sensor_values != dict(C1551='47nF', C1552='4.7nF', C1553='47nF',
            CT155='HO 6-P/SP33',H1551='M2',H1552='M2',J155='BM05B-SRSS-TB',
            J156='XT30UPB-M', J157='ESQ-103-34-T-D', W155='1mm Cu formed',
            U160='TPSM53604RDA', U161='TPS259470LRPWR',
            R160='10k 0.1%', R161='2k43 0.1%', R162='29k4 0.1%', R163='10k 0.1%',
            R164='36k5 0.1%', R165='10k 0.1%', R166='1k24 0.1%',
            C160='10u 50V X7R', C161='10u 50V X7R', C162='100n 50V',
            C171='47u 16V X5R', C172='47u 16V X5R',
            C163='47u 16V X5R', C164='47u 16V X5R', C165='47n 25V', C166='1u 16V',
            U169='LT6654AHS6-2.5', C182='1u 16V', C183='100n 50V', Q171='BSC030P03NS3 G',
            Q172='MMBT3906LT1G', R185='10k 0.1%', R186='10k 0.1%', U168='TLV9031DBVR', Q169='DMN2056U', Q170='2N7002', R181='3R9 1% HP',
            R182='523k 0.1%', R183='9k76 0.01%', R184='9k15 0.01%', C181='100n 50V',
            U166='TPS3808G25DBVR', C177='100n 50V', U167='TPS70950DBVR', C178='100n 50V', C179='10u 10V X5R', C180='100n 50V', Q168='2N7002', R180='100k 0.1%', U162='TLV9031DBVR', U163='OPA197IDBVR', U164='LT6654AHS6-2.5', U165='LT6654AHS6-2.5',
            C173='1u 16V', C174='100n 50V', C175='1u 16V', C176='100n 50V',
            C167='10n 50V C0G', C168='100n 50V', C169='100n 50V', C170='47n 16V X7R',
            R167='9k76 0.01%', R168='9k 0.01%', R169='9k59 0.01%', R170='9k 0.01%',
            R171='1k 0.1%', R172='1M 0.1%', R173='40k2 0.1%',
            Q165='MMBT3906LT1G', Q166='2N7002', Q167='2N7002',
            R175='10k 0.1%', R176='22k 0.1%', R177='10k 0.1%', R178='47k 0.1%', R179='100R 0.1%'):
        raise ValueError('CT155 component or filter mismatch')
    power_nets = {
        "VIN_FEED": "J156.2 W155.1",
        "VIN_SENSED": "W155.2 Q171.1 Q171.2 Q171.3 Q172.2 U169.4 C183.1 Q165.2 R175.1 R178.1 U167.1 C178.1 U164.4 U165.4 C174.1 C176.1 C168.1",
        "VIN_BUCK": "Q171.5 U160.1 U160.14 C160.1 C161.1 C162.1",
        "VIN_RETURN": ("J156.1 J157.6 U160.3 U160.10 U160.11 U160.12 U160.15 U161.8 "
                       "C160.2 C161.2 C162.2 C163.2 C164.2 C171.2 C172.2 C165.2 C166.2 R161.2 R163.2 R165.2 R166.2 "
                       "U162.2 U163.2 U164.1 U164.2 U165.1 U165.2 C173.2 C174.2 C175.2 C176.2 C167.2 C168.2 C169.2 R168.1 R170.1 Q166.2 Q167.2 R177.2 U166.2 C177.2 U167.2 C178.2 C179.2 C180.2 Q168.2 R180.2 U168.2 C181.2 Q169.2 Q170.2 R184.1 U169.1 U169.2 C182.2 C183.2 R186.2"),
        "FB": "R160.1 R161.1 U160.9 R173.2",
        "RAW5": "U160.7 U160.8 R160.2 R162.1 R164.1 U161.5 C163.1 C164.1 C171.1 C172.1 U163.5 C169.1 R169.1",
        "SAFE5": "U167.5 C179.1 U162.5 C180.1 C177.1 U166.6 U168.5 C181.1",
        "DUMP": "U168.1 Q169.1 Q170.1 R182.1",
        "CLAMPDET": "U168.3 R183.1 R184.2 R182.2",
        "BLEED5": "Q169.3 R181.1",
        "TRIP5": "U162.1 R180.1 Q168.1",
        "UV": "R162.2 R163.1 U161.1 Q167.3 U166.1", "OV": "R164.2 R165.1 U161.2",
        "SLEW": "U161.7 R179.1", "SLEW_RC": "R179.2 C165.1", "LIMIT": "U161.9 R166.1",
        "SYS5": "J157.2 U161.6 C166.1 R167.2 R183.2 R181.2",
        "PEAK_TIMER": "U161.10 C167.1",
        "RUN": "U160.2 Q168.3 Q166.3 R176.2 R178.2 Q170.3 R185.1",
        "BASE": "Q165.1 R175.2 R176.1",
        "KILL": "Q165.3 Q166.1 Q167.1 R177.1",
        "VGUARD": "R167.1 R168.2 U162.3",
        "TRIM": "R172.1 U163.1 R173.1 C170.1",
        "VSENSE": "R169.2 R170.2 U163.3",
        "SUM": "R171.1 R172.2 C170.2 U163.4",
        "REF25": "R171.2 U164.6 C173.1",
        "SHUTREF": "U162.4 U165.6 C175.1 U166.5",
        "BAKREF": "U169.6 U168.4 C182.1",
        "ISOBASE": "Q172.1 R185.2",
        "DISCONNECT": "Q171.4 Q172.3 R186.1",
    }
    for net, expected in power_nets.items():
        actual = {pin for pin, name in sensor.items() if name == net}
        if actual != set(expected.split()):
            raise ValueError(f"Incorrect J207 path at {net}: {actual}")
    for pin in "J157.1 J157.3 J157.4 J157.5 U160.4 U160.5 U160.6 U160.13 U161.3 U161.4 U164.3 U164.5 U165.3 U165.5 U169.3 U169.5 U166.3 U166.4".split():
        if not sensor.get(pin, "").startswith("unconnected-") or list(sensor.values()).count(sensor[pin]) != 1:
            raise ValueError(f"Unexpected contact {pin}")
    harness = rows("../Head/OptionA/vin-harness.csv")
    expected = {
        ("J207.2","J156.2","3802-0102-0150","CurrentVIN","0"),
        ("J207.1","J156.1","3802-0102-0150","CurrentReturn","0"),
        ("W155.1","W155.2","FixedPrimary","CurrentBoard","1"),
        ("W155.2","U160.1","CT155","CurrentBoard","0"),
        ("U160.7","U161.5","CT155","CurrentBoard","0"),
        ("U161.6","J157.2","CT155","CurrentBoard","0"),
        ("J156.1","U160.15","CT155","CurrentBoard","0"),
        ("U160.15","J157.6","CT155","CurrentBoard","0"),
        ("J157.2","JSPI.2","ESQ-103-34-T-D","CurrentBoard","0"),
        ("J157.6","JSPI.6","ESQ-103-34-T-D","CurrentBoard","0"),
    }
    if len(harness) != len(expected) or {
            (r["from"],r["to"],r["part"],r["feature"],r["turns"]) for r in harness} != expected:
        raise ValueError("Incorrect J207 stock cable, primary or JSPI assignment")
    monitor_channels = [
        ('JANALOG.4','MON_3V3','CurrentSupply','C1551.1'),
        ('J208.1','ADC_GND','CurrentGround','C1551.2 C1552.2 C1553.2'),
        ('JANALOG.11','ADC_A2','CurrentSignal','C1552.1'),
        ('JANALOG.12','ADC_A3','CurrentReference','C1553.1')]
    for n,(dest,net,feature,caps) in enumerate(monitor_channels,1):
        j,ct = f'J155.{n}', f'CT155.{n}'
        expected_links.update([(j,dest,net,feature),(ct,j,net,f'CT155Pad{n}')])
        actual_pins={k for k,v in sensor.items() if v==sensor[j]}
        if sensor[j] != net or actual_pins!={ct,j,*caps.split()}:
            raise ValueError(f'CT155 channel {n} incorrect {actual_pins}')
    for pin in ('J155.5','CT155.5'):
        if pin not in sensor or not sensor[pin].startswith('unconnected-') or list(sensor.values()).count(sensor[pin])!=1:
            raise ValueError('CT155 OCD or reserved contact connected')
    for cap,pin,net,label,feature in [
            ('C1551','1','MON_3V3','Supply','SupplyBypass'),
            ('C1552','3','ADC_A2','Signal','SignalFilter'),
            ('C1553','4','ADC_A3','Reference','ReferenceFilter')]:
        expected_links.add((cap+'.1','CT155.'+pin,net,feature))
        expected_links.add((cap+'.2','CT155.2','ADC_GND',label+'Return'))
    if rows('../Head/OptionA/current.csv') != [dict(sensor='CT155',
            positive_from='J207.2',positive_to='U160.1',turns='1',
            return_from='J207.1',return_to='U160.15',through_return='0',ocd='NC',
            monitored_rail='VIN_SENSED_12V',regulated_rail='SYS5_5V',
            regulated_to='JSPI.2',regulated_return='JSPI.6')]:
        raise ValueError('VIN magnetic path reversed, cancelled or bypassed')
    parts=[(r['References'],r['Qty'],r['Part']) for r in rows('../BOM.csv') if r['Variant']=='ADC73']
    if sorted(parts)!=[('C1551 C1553','2','GRM188R71H473KA61D'),
                       ('C1552','1','GRM188R71H472KA01D'),('CT155','1','HO 6-P/SP33'),
                       ('J155','1','BM05B-SRSS-TB')]:
        raise ValueError('VIN monitor BOM mismatch')
    if [(r['Mate'],r['Release']) for r in rows('../BOM.csv') if r['References']=='J155'] != [('SHR-05V-S','HOLD')]:
        raise ValueError('CT155 mate or hold mismatch')
    links = [(r['from'],r['to'],r['net'],r['feature']) for r in rows('../Head/OptionA/sense.csv')]
    if set(links) != expected_links or len(links) != len(expected_links):
        raise ValueError('Incorrect differential sense or UNO Q connection')
    print('J206 and J51 to INA500C and JANALOG A0/PA4 A1/PA5 and CT155 A2/A3 design matched, connections=',len(links))



def main():
    base = Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'power51'
    base.mkdir(parents=True,exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=base))
    print(out,flush=True)
    interfaces(out)
    schematic(out)
    for program, args, marker in [
        ('Panel51/check.py', [], 'PASS static circuit'),
        ('Motor51/check.py', [out/'motor'], 'PASS modeled'),
        ('Startup51/qualify.py', ['--baseline','--out',out/'startup'], 'Conditional demand screen complete')]:
        log = out/(program.split('/')[0]+'.log')
        with log.open('w') as f:
            result = subprocess.run([sys.executable,'-B',POWER/program,*args],cwd=ROOT,
                                    stdout=f,stderr=subprocess.STDOUT)
        output = log.read_text()
        print(output,flush=True)
        result.check_returncode()
        if marker not in output:
            raise ValueError('Missing evidence from '+program)
    print('P51 conditional electrical screens complete. Physical qualification open.')


if __name__ == '__main__':
    main()
