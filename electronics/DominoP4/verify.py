"""Compare KiCad export with the harness endpoint schedule including pin polarity."""
import sys
import xml.etree.ElementTree as ET
expected={
  "Q_GND": "J1.1 J2.1 J3.1 J17.1 J17.5 J18.1 J18.5",
  "Q_3V3": "J1.2 J2.2 J3.2 J17.3 J18.3",
  "Q_SDA": "J1.3 J2.3 J3.3 J17.2 J18.2",
  "Q_SCL": "J1.4 J2.4 J3.4 J17.4 J18.4",
  "SPK_DATA": "J20.5 J8.5",
  "SPK_CLK": "J20.3 J8.3",
  "SPK_WS": "J20.4 J8.4",
  "I2S_IN": "J19.4 J6.4 J7.4",
  "BCLK": "J19.3 J6.3 J7.3",
  "LRCLK": "J19.5 J6.5 J7.5",
  "MIC_1V8": "J19.1 J6.1 J7.1 J7.6",
  "MIC_GND": "J19.2 J6.2 J6.6 J7.2",
  "AUX_RTN": "J20.2 J8.2 J13.2 J14.2 J15.2 J16.2",
  "L_MINUS": "J9.1 J11.1",
  "L_PLUS": "J9.2 J11.2",
  "R_MINUS": "J10.1 J12.1",
  "R_PLUS": "J10.2 J12.2",
  "AMP_5V": "J20.1 J8.1 J13.1 J15.1 F1.2",
  "AUX_5V": "J14.1 F1.1 F2.1",
  "DRIVE_5V": "F2.2 J16.1"
}
unused = {'J8.6','U201.7','U201.11'}
expected.update({
  "Head distribution/MIC_V": "J201.1 J202.1 J203.1 C204.1 U201.1",
  "Head distribution/MIC_GND": "J201.2 J202.2 J203.2 C204.2 U201.2 U201.6 U201.8",
  "Head distribution/AUDIO_RETURN": "J204.2 J205.2 C201.2 C202.2 C203.2 C205.2 U201.9 U201.15",
  "Head distribution/BIT_CLK": "J201.3 R201.1 R202.1 U201.3",
  "Head distribution/SPK_CLK": "U201.14 R203.1",
  "Head distribution/SPK_DATA": "U201.12 J204.5",
  "Head distribution/SPK_WS": "U201.13 R206.1",
  "Head distribution/HF01_12V": "J206.2 J207.2 R207.1 TP201.1",
  "Head distribution/VIN_RETURN": "J206.1 J207.1 R208.1 TP202.1",
  "Head distribution/HS_P": "R207.2 U202.1",
  "Head distribution/HS_N": "R208.2 U202.3",
  "Head distribution/PS_P": "J209.2 U203.1",
  "Head distribution/PS_N": "J209.1 U203.3",
  "Head distribution/BUF0": "U202.4 R209.1",
  "Head distribution/BUF1": "U203.4 R210.1",
  "Head distribution/ADC_A0": "R209.2 C208.1 J208.3",
  "Head distribution/ADC_A1": "R210.2 C209.1 J208.4",
  "Head distribution/ADC_3V3": "J208.2 U202.6 U203.6 C206.1 C207.1",
  "Head distribution/ADC_GND": "J208.1 U202.2 U202.5 U203.2 U203.5 C206.2 C207.2 C208.2 C209.2",
  "Head distribution/BIT_CLK_MICL": "R201.2 J202.3",
  "Head distribution/BIT_CLK_MICR": "R202.2 J203.3",
  "Head distribution/BIT_CLK_AMP": "R203.2 J204.3",
  "Head distribution/CAPTURE": "J201.4 J202.4 J203.4",
  "Head distribution/FRAME_CLK": "J201.5 R204.1 R205.1 U201.4",
  "Head distribution/FRAME_CLK_MICL": "R204.2 J202.5",
  "Head distribution/FRAME_CLK_MICR": "R205.2 J203.5",
  "Head distribution/FRAME_CLK_AMP": "R206.2 J204.4",
  "Head distribution/PLAYBACK": "J201.6 U201.5",
  "Head distribution/AUDIO_5V": "J205.1 J204.1 C201.1 C202.1 C203.1 C205.1 U201.10 U201.16",
  "Torso distribution/RTN": "J101.1 J102.1 J103.1 J104.1 C101.2 C102.2 C103.2 D101.2 J105.1",
  "Torso distribution/MOTOR_5V": "J101.2 J102.2 J103.2 J104.2 C101.1 C102.1 C103.1",
  "Torso distribution/DXL_TTL_EXT": "J105.2 D101.1 R101.1",
  "Torso distribution/DXL_TTL": "R101.2 J104.3 J103.3 J102.3",
  "Host and media/HD_D2_P": "J301.1 J302.1",
  "Host and media/HD_D2_SH": "J301.2 J302.2",
  "Host and media/HD_D2_N": "J301.3 J302.3",
  "Host and media/HD_D1_P": "J301.4 J302.4",
  "Host and media/HD_D1_SH": "J301.5 J302.5",
  "Host and media/HD_D1_N": "J301.6 J302.6",
  "Host and media/HD_D0_P": "J301.7 J302.7",
  "Host and media/HD_D0_SH": "J301.8 J302.8",
  "Host and media/HD_D0_N": "J301.9 J302.9",
  "Host and media/HD_CLK_P": "J301.10 J302.10",
  "Host and media/HD_CLK_SH": "J301.11 J302.11",
  "Host and media/HD_CLK_N": "J301.12 J302.12",
  "Host and media/HD_CEC": "J301.13 J302.13",
  "Host and media/HD_HEAC": "J301.14 J302.14",
  "Host and media/HD_DDC_SCL": "J301.15 J302.15",
  "Host and media/HD_DDC_SDA": "J301.16 J302.16",
  "Host and media/HD_DDC_GND": "J301.17 J302.17",
  "Host and media/HD_V5": "J301.18 J302.18",
  "Host and media/HD_HPD": "J301.19 J302.19",
  "Host and media/CSI_D0_N": "J303.2 J304.2",
  "Host and media/CSI_D0_P": "J303.3 J304.3",
  "Host and media/CSI_D1_N": "J303.5 J304.5",
  "Host and media/CSI_D1_P": "J303.6 J304.6",
  "Host and media/CSI_CK_N": "J303.8 J304.8",
  "Host and media/CSI_CK_P": "J303.9 J304.9",
  "Host and media/CSI_IO0": "J303.17 J304.11",
  "Host and media/CSI_IO1": "J303.18 J304.12",
  "Host and media/CSI_SCL": "J303.20 J304.13",
  "Host and media/CSI_SDA": "J303.21 J304.14",
  "Host and media/CSI_V33": "J303.22 J304.15",
  "Host and media/CSI_GND": "J303.1 J303.4 J303.7 J303.10 J303.13 J303.16 J303.19 J304.1 J304.4 J304.7 J304.10",
  "Host and media/TOUCH_VBUS": "J305.1 J306.1",
  "Host and media/TOUCH_DM": "J305.2 J306.2",
  "Host and media/TOUCH_DP": "J305.3 J306.3",
  "Host and media/TOUCH_GND": "J305.4 J306.5",
  "Host and media/DSP_VBUS": "J307.1 J308.1",
  "Host and media/DSP_DM": "J307.2 J308.2",
  "Host and media/DSP_DP": "J307.3 J308.3",
  "Host and media/DSP_GND": "J307.4 J308.4",
  "Host and media/PD_CABLE": "J309.1 J310.1",
  "Host and media/HOST_LINK": "J311.1 J312.1"
})
unused.update({'J303.11','J303.12','J303.14','J303.15','J306.4'})
expected.update({
  "Drive and supply/DXL_USB": "J401.1 J402.1",
  "Drive and supply/BUS_GND": "J403.1 J404.1",
  "Drive and supply/BUS_TTL": "J403.3 J404.2",
  "Drive and supply/F2_OUT": "J411.1 J412.2",
  "Drive and supply/F2_RETURN": "J411.2 J412.1",
  "Drive and supply/DC_COMMON": "J423.1 J414.2 J415.2 J416.2",
  "Drive and supply/AUX12": "J423.2 J414.1",
  "Drive and supply/FT_IN": "J417.1 F401.1",
  "Drive and supply/FT_OUT": "F401.2 J422.1",
  "Drive and supply/FT_RTN": "J417.2 J422.2",
  "Drive and supply/FM_IN": "J418.1 F402.1",
  "Drive and supply/FM_OUT": "F402.2 J420.2",
  "Drive and supply/FM_RTN": "J418.2 J420.1",
  "Drive and supply/FH_IN": "J419.1 F403.1",
  "Drive and supply/FH_OUT": "F403.2 J421.2",
  "Drive and supply/FH_RTN": "J419.2 J421.1",
  "Drive and supply/BUCK_OUT": "J415.1 J416.1",
  "Drive and supply/M1_RTN": "J405.1 J406.1",
  "Drive and supply/M1_VDD": "J405.2 J406.2",
  "Drive and supply/M1_DATA": "J405.3 J406.3",
  "Drive and supply/M2_RTN": "J407.1 J408.1",
  "Drive and supply/M2_VDD": "J407.2 J408.2",
  "Drive and supply/M2_DATA": "J407.3 J408.3",
  "Drive and supply/M3_RTN": "J409.1 J410.1",
  "Drive and supply/M3_VDD": "J409.2 J410.2",
  "Drive and supply/M3_DATA": "J409.3 J410.3"
})
unused.add("J403.2")
expected.update({
    "Power distribution/VIN_12": "J501.1 F501.1",
    "Power distribution/PROTECTED_IN": "F501.2 D501.1 J502.1",
    "Power distribution/INPUT_RTN": "J501.2 J502.2 D501.2",
    "Power distribution/REG_5V": "J503.1 F502.1 F503.1 D502.1",
    "Power distribution/DRIVE": "F502.2 J504.1",
    "Power distribution/AMP": "F503.2 J505.1",
    "Power distribution/OUTPUT_RTN": "J503.2 J504.2 J505.2 D502.2"
})
required = {name: set(pins.split()) for name, pins in expected.items()}


def endpoint(node):
    return node.attrib['ref'] + '.' + node.attrib['pin']


def verify(tree):
    actual, nc, seen = {}, set(), set()
    for net in tree.findall('./nets/net'):
        name = net.attrib['name'].lstrip('/')
        nodes = net.findall('node')
        pins = {endpoint(n) for n in nodes}
        if not pins or pins & seen or len(pins) != len(nodes) or name in actual:
            raise ValueError(f'Empty or duplicate net or pin on {name}')
        seen.update(pins)
        marked = {endpoint(n) for n in nodes if 'no_connect' in n.get('pintype','')}
        if marked:
            if len(nodes) != 1:
                raise ValueError(f'Connected reserved pin on {name}')
            nc.update(marked)
        else:
            actual[name] = pins
    if nc != unused:
        raise ValueError(f'Unexpected reserved pin change {nc ^ unused}')
    if actual != required:
        raise ValueError({k:(actual.get(k),required.get(k)) for k in actual.keys() | required.keys()
                          if actual.get(k) != required.get(k)})


def reject(tree, case):
    try:
        verify(tree)
    except ValueError:
        return
    raise RuntimeError(f'Missed {case}')


def connectivity(tree):
    """Count unordered pin pairs sharing a net, excluding reserved singletons."""
    from itertools import combinations
    wanted = {pair for pins in required.values() for pair in combinations(sorted(pins), 2)}
    groups = [sorted(endpoint(n) for n in net.findall('node'))
              for net in tree.findall('./nets/net')]
    actual = {pair for pins in groups for pair in combinations(pins, 2)}
    assigned = {pin for pins in groups if len(pins) > 1 for pin in pins}
    return (len(actual & wanted), len(set.union(*required.values()) - assigned),
            len(actual - wanted))


def check(tree):
    verify(tree)
    baseline = connectivity(tree)
    nets = tree.findall('./nets/net')
    count = 0
    for net in nets:
        for node in net.findall('node'):
            net.remove(node)
            reject(tree, 'disconnected ' + endpoint(node))
            if endpoint(node) not in unused:
                connected, missing, _ = connectivity(tree)
                if not missing or connected >= baseline[0]:
                    raise RuntimeError('Missed open in pin pair measurement')
            net.append(node)
            count += 1
    active = [n for n in nets if n.attrib['name'].lstrip('/') in required]
    bridges = 0
    for i, first in enumerate(active):
        for second in active[i+1:]:
            nodes = second.findall('node')
            for node in nodes:
                second.remove(node)
                first.append(node)
            parent = tree.find('nets')
            parent.remove(second)
            reject(tree, 'short between ' + first.get('name') + ' and ' + second.get('name'))
            if connectivity(tree)[2] != len(nodes)*(len(first.findall('node'))-len(nodes)):
                raise RuntimeError('Incorrect bridged pin pair count')
            parent.append(second)
            for node in nodes:
                first.remove(node)
                second.append(node)
            bridges += 1
    pins = {endpoint(n): n for n in tree.findall('./nets/net/node')}
    for a, b, case in [('J3.3', 'J3.4', 'SDA/SCL reversal'),
                       ('J208.3', 'J208.4', 'A0/A1 reversal'),
                       ('J208.1', 'J208.2', 'ADC supply reversal'),
                       ('J209.1', 'J209.2', 'panel sense reversal'),
                       ('U202.1', 'U202.3', 'head sense reversal')]:
        first, second = pins[a], pins[b]
        p, q = first.get('pin'), second.get('pin')
        first.set('pin', q)
        second.set('pin', p)
        reject(tree, case)
        first.set('pin', p)
        second.set('pin', q)
    verify(tree)
    print(f'KiCad connector check passed for {len(active)} nets and {len(unused)} reserved contacts')
    if connectivity(tree) != baseline or baseline[1:] != (0, 0):
        raise RuntimeError('Unexpected connectivity after restoring netlist')
    print(f'connected_pairs={baseline[0]}\nunassigned={baseline[1]}\nshorts={baseline[2]}')
    print(f'control_detected={count} disconnected contacts and {bridges} bridged nets')
    print(f'Rejected {count} disconnected contacts, {bridges} net shorts, SDA/SCL reversal and four ADC reversals. Restored export passed.')



def check_mates(tree):
    import csv
    from pathlib import Path
    with Path(__file__).with_name('mates.csv').open() as f:
        rows = list(csv.DictReader(f))
    pairs = [(r['a'], r['b']) for r in rows]
    for row in rows:
        expected_scope = ('diagram only - DO NOT FIT' if row['a'].startswith(('J16.','J412.','J416.','J404.'))
                          else 'current design - hold')
        if row['scope'] != expected_scope:
            raise ValueError(('wrong installed scope',row))
    head_map = {(f'J{ref}.{pin}',f'J{dest}.{pin}')
                for ref,dest,count in [(202,6,5),(203,7,5),(204,8,5),(205,13,2)]
                for pin in range(1,count+1)}
    head_map.update({('J6.2','J6.6'), ('J7.1','J7.6')})
    if {(a,b) for a,b in pairs if a.startswith(('J2','J6.','J7.'))} != head_map:
        raise ValueError('Keyed microphone or amplifier pin order changed')
    panel = Path(__file__).with_name('Power')/'Panel51'/'harness.csv'
    with panel.open() as f:
        power = {(r['from'], r['to']) for r in csv.DictReader(f)}
    if {(a,b) for a,b in power if b.startswith(('J206.', 'J207.'))} != {('S51.a','J206.2'),('S52.a','J206.1')}:
        raise ValueError('Incorrect keyed 12 V input or unqualified VIN lead')
    with Path(__file__).with_name('continuity.csv').open() as f:
        continuity = [(r['from'],r['to']) for r in csv.DictReader(f)]
    if continuity != [(a,b) for a,b in pairs if (a,b) in head_map]:
        raise ValueError('Stale keyed continuity schedule')
    # Keep the root functional diagram out of the wire graph. Otherwise
    # its logical connections could conceal a missing physical lead.
    groups = {}
    for net in tree.findall('./nets/net'):
        name = net.attrib['name']
        if name.startswith(('/Drive and supply/', '/Head distribution/', '/Torso distribution/')):
            for node in net.findall('node'):
                groups[endpoint(node)] = name
    series_damping = [('R101.1','R101.2'), ('R201.1','R201.2'), ('R202.1','R202.2'),
                      ('R203.1','R203.2'), ('R204.1','R204.2'), ('R205.1','R205.2'), ('R206.1','R206.2')]
    def evaluate(links, power=None):
        # No qualified source for J201 or UNO cable for J207. Root J19/J20
        # are diagram aliases and must never become extra physical conductors.
        if any(pin.split('.')[0] in {'J201','J207','J19','J20','J4','J5'}
               for pair in links for pin in pair):
            return False
        sets = {group:{group} for group in groups.values()}
        for a,b in list(links) + series_damping:
            a,b = groups.get(a,a),groups.get(b,b)
            union = sets.get(a,{a}) | sets.get(b,{b})
            for v in union:
                sets[v] = union
        def connected(*pins):
            parts = [groups.get(p,p) for p in pins]
            return set(parts) <= sets.get(parts[0],set())
        paths = ['J16.1 J101.2 J406.2 J408.2 J410.2',
                 'J16.2 J101.1 J406.1 J408.1 J410.1 J403.1',
                 'J403.3 J406.3 J408.3 J410.3','J415.1 J14.1','J415.2 J14.2',
                 'J201.2 J6.2 J7.2 J6.6 U201.2','J8.2 J13.2 U201.9',
                 'J201.1 J6.1 J7.1 J7.6 U201.1','J201.3 J6.3 J7.3 U201.3',
                 'J201.5 J6.5 J7.5 U201.4','J201.4 J6.4 J7.4','J201.6 U201.5',
                 'U201.14 J8.3','U201.13 J8.4','U201.12 J8.5','J13.1 J8.1',
                 'J206.2 J207.2','J206.1 J207.1']
        if power is not None:
            audio,drive=power
            paths = [path for path in paths if not path.startswith(('J16.', 'J415.', 'J8.2 ', 'J13.1 '))]
            paths += ['J415.2 J14.2 J15.2 J16.2 J101.1 J406.1 J408.1 J410.1 J403.1 J8.2 J13.2 U201.9',
                      'J415.1 J14.1 F1.1 F2.1']
            for closed,branch in [(audio,'F1.2 J15.1 J13.1 J205.1 J8.1'),
                                  (drive,'F2.2 J16.1 J101.2 J406.2 J408.2 J410.2')]:
                if closed:
                    paths[-1]+=' '+branch
                else:
                    paths.insert(0,branch)
        return (all(connected(*path.split()) for path in paths)
                and len({id(sets[groups.get(p,p)]) for p in (path.split()[0] for path in paths)}) == len(paths))
    if not evaluate(pairs):
        raise ValueError('Disconnected or shorted cable assembly')
    for index, (a,b) in enumerate(pairs):
        if evaluate(pairs[:index] + pairs[index+1:]):
            raise ValueError(f'Missing or redundant mating link went unnoticed: {a} to {b}')
    print(f'Rejected all {len(pairs)} individual disconnected mating links.')
    reverse = {'J101.1':'J101.2','J101.2':'J101.1'}
    if evaluate([(a,reverse.get(b,b)) for a,b in pairs]):
        raise ValueError('Missed reversed power')
    if evaluate([pair for pair in pairs if pair[1]!='J7.6']):
        raise ValueError('Missed open right microphone strap')
    for bridge in [('J201.1','J5.2'), ('J202.1','J204.1'), ('J202.2','J204.2'),
                   ('J202.3','J204.3'), ('J202.5','J204.4'), ('J207.2','J204.1')]:
        if evaluate(pairs + [bridge]):
            raise ValueError(('unsafe mate accepted', bridge))
    print('Rejected wrong supply, isolator bypasses, reversed power and open SEL.')

    with Path(__file__).with_name('branches.csv').open() as f:
        leads=[(r['a'],r['b']) for r in csv.DictReader(f)]
    for audio in (False,True):
        for drive in (False,True):
            fitted=[(f'F{i}.1',f'F{i}.2') for i,on in enumerate((audio,drive),1) if on]
            def valid(wires):
                return evaluate(pairs+wires+fitted,(audio,drive))
            if not valid(leads):
                raise ValueError(('branch continuity',audio,drive))
            for i,lead in enumerate(leads):
                if valid(leads[:i]+leads[i+1:]):
                    raise ValueError(('undetected open',lead))
            for fault in [('J14.1','J14.2'),('J13.1','J16.1'),('F1.1','F1.2'),('F2.1','F2.2')]:
                if fault in fitted or (audio and drive and fault[0]=='J13.1'):
                    continue
                if valid(leads+[fault]):
                    raise ValueError(('undetected bridge',fault))
            print(f'F1={int(audio)} F2={int(drive)} branch_leads={len(leads)} open_controls={len(leads)}')

if __name__ == '__main__':
    export = ET.parse(sys.argv[1])
    from pathlib import Path
    source=Path(export.findtext('design/source')).resolve()
    if source!=Path(__file__).resolve().with_name('DominoP4.kicad_sch'):
        raise ValueError(source)
    sheets=export.findall('./design/sheet')
    if len(sheets)!=6:
        raise ValueError("Unexpected hierarchy")
    roles={'J19':'J202 GH5','J20':'J204 PH5','J201':'JMISC MI2S0','J301':'Hub HDMI A','J302':'LCD HDMI A','J303':'ASX B3 CSI0','J304':'IMX219 V2',
           'J305':'Hub USB A1','J306':'Touch micro B','J307':'Hub USB A2','J308':'MCH USB B',
           'J309':'PD supply','J310':'Hub PD IN','J311':'Hub captive C','J312':'UNO Q USB C',
           'J202':'MIC L','J203':'MIC R','J204':'AMP','J102':'M1 FRONT','J103':'M2 REAR',
           'J104':'M3 YAW','J501':'12V IN','J502':'BUCK VIN','J503':'BUCK OUT 5V',
           'J504':'ACTUATORS','J505':'AUDIO'}
    parts={c.get('ref'):c.findtext('value') for c in export.findall('./components/comp')}
    def roles_match(values):
        return all(values.get(ref)==role for ref,role in roles.items())
    if not roles_match(parts):
        raise ValueError({ref:parts.get(ref) for ref in roles if parts.get(ref)!=roles[ref]})
    swaps=0
    for a,b in [('J305','J307'),('J202','J203'),('J102','J103'),('J502','J503')]:
        trial=parts.copy()
        trial[a],trial[b]=parts[b],parts[a]
        if roles_match(trial):
            raise ValueError("Undetected connector role swap")
        swaps+=1
    print(f'KiCad connector source={source} sheets={len(sheets)} roles_checked={len(roles)} swaps_detected={swaps}')
    check(export)
    check_mates(export)
