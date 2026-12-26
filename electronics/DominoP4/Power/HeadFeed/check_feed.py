"""Design checks for the UHP harness. No thermal, dynamic or fault-clearing qualification."""
import csv
import zipfile
import xml.etree.ElementTree as ET
from math import sqrt
from pathlib import Path

LEGACY_W = 5 * (3 * 1.47 + 1.50) / .85
TORSO_W = 5 * 1.50 / .85
MOTOR_W = 5.348 * 5.22 / .85
HEAD_W = 25 / .9
FULL_HEAD_W = HEAD_W + 10.8 * (5.1 * (1 + 471e-6 * 1.2 * 3.82e-6 / (47e-9 * .95)) / (.8 * (10.8 - .7)) + .010)
SOURCE_A = 12
FUSE_A = 4
MAX_PAIR_OHM = .12


def load(voltage, power, resistance):
    # I*(V - I*R) = P. Take only the low-current, high-voltage root.
    disc = voltage**2 - 4 * resistance * power
    if disc < 0:
        raise ValueError("No steady-state solution for this constant-power load")
    amps = 2 * power / (voltage + sqrt(disc))
    return amps, voltage - amps * resistance


def check_source(rows):
    expected = {
        'AC1.L': ('PSU.TB1.1', 'ACBranchWire0', '18 AWG 3 mm OD'),
        'AC1.N': ('PSU.TB1.2', 'ACBranchWire1', '18 AWG 3 mm OD'),
        'AC1.PE': ('PSU.TB1.3', 'ACBranchWire2', '18 AWG 3 mm OD green/yellow'),
        'PSU.DC.3': ('Split.POS', 'DCTrunkPositive', '12 AWG 2.70 mm envelope'),
        'PSU.DC.2': ('Split.RET', 'DCTrunkReturn', '12 AWG 2.70 mm envelope'),
    }
    actual = {r['from']: (r['to'], r['route'], r['wire']) for r in rows}
    if len(rows) != len(expected) or actual != expected:
        raise ValueError('UHP supply, ground or split wiring mismatch')


def trunk(rows, model):
    for ref,part,note in [
        ('DCTrunkPositive DCTrunkReturn','55A0111-12-2 / 55A0111-12-0',
         'Copper pair 163 mm max combined incl tails - 2.3 mOhm max hot aged incl contacts and joints'),
        ('Split.POS Split.RET','Insulated ultrasonic copper 1-to-3 weld',
         '12 AWG in to three 16 AWG out - validate fault withstand')]:
        if [(r['Qty'],r['Part'],r['Use']) for r in rows if r['References']==ref] != [('2',part,note)]:
            raise ValueError(('wrong shared harness BOM',ref))
    with zipfile.ZipFile(model) as f:
        doc = ET.fromstring(f.read('Document.xml'))
    for leg,cut in [('Positive',74),('Return',89)]:
        node = doc.find(f'./ObjectData/Object[@name="DCTrunk{leg}"]/Properties/'
                        'Property[@name="RouteLength"]/Float')
        if node is None or not 0 < float(node.get('value')) < cut-18:
            raise ValueError(('no trunk termination allowance',leg))


def source():
    folder = Path(__file__).parent
    with (folder / 'source.csv').open() as f:
        rows = list(csv.DictReader(f))
    check_source(rows)
    with (folder.parents[1] / 'BOM.csv').open() as f:
        bom = list(csv.DictReader(f))
        installed = [(r['References'], r['Part'], r['Qty']) for r in bom]
    model = folder.parents[3]/'mechanical/domino-p4-electronics.FCStd'
    trunk(bom,model)
    for ref in ('DCTrunkPositive DCTrunkReturn','Split.POS Split.RET'):
        try:
            trunk([dict(r,Use='legacy 15 mOhm') if r['References']==ref else r for r in bom],model)
        except ValueError:
            continue
        raise ValueError('missed obsolete harness '+ref)
    for ref, part, qty in [('FT FM FH holders','0FHM0003ZXJH','3'), ('AC1', '6100.3200', '1'), ('AC cord', '6009.1214', '1'),
                           ('AC1 contacts', '520982-2', '3'), ('PSU', 'UHP-200-12', '1')]:
        if [(p, n) for r, p, n in installed if r == ref] != [(part, qty)]:
            raise ValueError(('Grounded source BOM mismatch', ref))
    return [(r['from'], r['to']) for r in rows]


def source_controls():
    with Path(__file__).with_name('source.csv').open() as f:
        rows = list(csv.DictReader(f))
    variants = [rows+[dict(rows[0])]]
    for i, row in enumerate(rows):
        variants.extend([rows[:i]+rows[i+1:], rows[:i]+[dict(row,wire='24 AWG')]+rows[i+1:]])
        for j in range(i+1, len(rows)):
            swapped = [r.copy() for r in rows]
            swapped[i]['to'], swapped[j]['to'] = swapped[j]['to'], swapped[i]['to']
            variants.append(swapped)
    variants.append(rows+[{'from':'AC1.PE', 'to':'Split.RET', 'route':'jumper', 'wire':'18 AWG'}])
    for bad in variants:
        try:
            check_source(bad)
        except ValueError:
            continue
        raise RuntimeError('Missed UHP source miswire')
    print('UHP source fault variants rejected', len(variants))


def check(rows):
    source()
    intended = {
        'Split.POS_T': 'FT.in', 'FT.out': 'J501.1', 'Split.RET_T': 'J501.2',
        'Split.POS_H': 'FH.in', 'FH.out': 'J801.2', 'Split.RET_H': 'J801.1',
        'Split.POS_M': 'FM.in', 'FM.out': 'J702.2', 'Split.RET_M': 'J702.1',
    }
    if len(rows) != len(intended) or {r['from']: r['to'] for r in rows} != intended:
        raise ValueError("Bad power or return topology")
    for row in rows:
        # Return transitions require rated splices. Wire sizes after the
        # transition describe the board end, never the splice input.
        start, end = row['from'], row['to']
        wire = row['wire'].split(' to ')
        if start.startswith('Split.') and not wire[0].startswith('16 AWG '):
            raise ValueError('Incorrect splice outlet gauge')
        if (start.startswith('Split.POS') or start.endswith('.out')) and wire[0] != '16 AWG orange':
            raise ValueError('wrong 0FHM0003ZXJH lead')
        if len(wire) != (1 if start.startswith('Split.POS') else 2):
            raise ValueError('Missing or unexpected splice')
        if end.startswith('J801.'):
            if not wire[-1].startswith('flexible stranded ') or float(row['stranded_mm2']) != .75:
                raise ValueError('J801 requires 0.75 mm²')
        elif end.startswith(('J501.', 'J702.')) and not wire[-1].startswith('18 AWG '):
            raise ValueError('Incorrect board gauge')


def main():
    source_controls()
    with Path(__file__).with_name('harness.csv').open() as f:
        rows = list(csv.DictReader(f))
    check(rows)
    variants = [[dict(row, **{'from': source}) if row['to'] == end else row for row in rows]
                for end, source in [('J702.1', 'J502.2'), ('J702.2', 'J502.1'), ('J702.2', 'Split.POS_M')]]
    variants += [[dict(row, to=other['to']) if row is chosen else
                  dict(row, to=chosen['to']) if row is other else row for row in rows]
                 for i, chosen in enumerate(rows) for other in rows[i+1:]]
    variants += (rows[:-1] + [dict(rows[-1], stranded_mm2='0.82')],
                    rows[:-2] + [dict(rows[-2], stranded_mm2=''), rows[-1]],
                    rows[:2] + rows[3:], rows[:-1],
                    [dict(rows[0], to='J501.1')] + rows[1:],
                    rows[:-1] + [dict(rows[-1], to='J501.2')])
    for variant in variants:
        try:
            check(variant)
        except ValueError:
            continue
        raise RuntimeError("Missed miswire")
    print("Split pair schedule matched, rejected variants",len(variants))
    shared = (TORSO_W + MOTOR_W + FULL_HEAD_W) / 12
    if shared <= 5:
        raise RuntimeError("Shared 5 A connector negative control did not fail")
    print(f"Rejected shared 5 A inlet and 4 A fuse at {shared:.3f} A")
    if load(11.34, LEGACY_W, .18)[1] >= 10.8:
        raise RuntimeError("Missed 180 mOhm ripple trough failure")
    print("Rejected 180 mOhm loop at 11.34 V", load(11.34, LEGACY_W, .18))
    for vin in (11.85, 12., 12.66):
        currents = []
        for branch, power in [('torso', TORSO_W), ('head', FULL_HEAD_W), ('motor', MOTOR_W)]:
            resistance = .130 if branch == 'motor' else MAX_PAIR_OHM
            amps, volts = load(vin, power, resistance)
            currents.append(amps)
            print(f"{vin:.2f} V, {branch}: {amps:.3f} A, load {volts:.3f} V, pair loss {amps**2 * resistance:.3f} W")
            if amps >= FUSE_A or volts < 10.8:
                raise RuntimeError("Branch outside provisional budget")
        if sum(currents) > SOURCE_A:
            raise RuntimeError("Overloaded source")
        print(f"Total {sum(currents):.3f} A, source margin {SOURCE_A-sum(currents):.3f} A")
    if load(11.4, FULL_HEAD_W, .30)[1] >= 10.8:
        raise RuntimeError("Expected 0.30 ohm loop to miss head voltage target")
    print("0.30 ohm head-loop negative control missed 10.8 V as expected")


if __name__ == '__main__':
    main()
