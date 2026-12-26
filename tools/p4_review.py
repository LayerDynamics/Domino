"""Inventory PCB references and evaluate design decisions independently of production evidence.

Add a proposal under boards with proposal=true and no PCB hash to review a
custom board before layout. Set decision to "custom justified" only after
comparison, minimum design, justification and reviewer are recorded. Supply
basis.source (repo-relative) and basis.sha256. Evidence keys match component
ids in --json. Each record takes numeric level 0..4, source and sha256,
revision, reviewer, result, uncertainty and next. Q0 is a conservative default
when no qualifying source is attached. A BOM selection alone proves no fit.

Use --json for every reference, including unresolved selections and PCB features.
Use --strict --architecture before design work and --strict for a manufacturing
evidence audit. A zero exit never authorizes fabrication or energizing hardware.
"""
import argparse
import csv
import p4_cables
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
REGISTER = 'docs/engineering/p4-review.json'
FIT = ('cost', 'power', 'volume', 'assembly', 'service', 'availability', 'components')
LEVELS = ('estimate', 'drawing', 'verified geometry', 'mated fit', 'physical test')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def filled(value):
    return isinstance(value, str) and value.strip().lower() not in (
        '', '-', 'tbd', 'none', 'unknown', 'pending', 'n/a', 'todo')


def evidence(root, record):
    path = (root / record.get('source', '')).resolve()
    return (root.resolve() in path.parents and path.is_file()
            and path.stat().st_size > 0 and digest(path) == record.get('sha256'))


def rows(path):
    with path.open(newline='', encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)


def inspect(root=ROOT, board=None):
    root = Path(root)
    cfg = json.loads((root / REGISTER).read_text())
    issues, architecture, components, boards = [], [], [], []
    designs = cfg['boards']
    if board and board not in designs:
        raise ValueError('No architecture record for ' + board)
    if not cfg['inventories'] or not cfg['interfaces']:
        raise ValueError('Missing inventory or interface ledger')
    pcbs = {}
    for path in sorted((root / 'electronics').rglob('*.kicad_pcb')):
        raw = path.read_text()
        count = len(re.findall(r'^\s*\(footprint\s+"', raw, re.M))
        if not count:
            continue
        if path.stem in pcbs:
            raise ValueError('Duplicate board name ' + path.stem)
        refs = re.findall(r'\(property\s+"Reference"\s+"([^"]+)"', raw)
        if len(set(refs)) != count or len(refs) != count:
            raise ValueError('Missing or duplicate KiCad references in ' + path.name)
        pcbs[path.stem] = (path, set(refs))
    if not pcbs:
        raise ValueError('No populated PCB found')
    bom = {}
    for source, item in cfg['inventories'].items():
        if digest(root / source) != item['sha256']:
            architecture.append('Inventory changed, reconcile ' + source)
        for row in rows(root / source):
            name = item.get('board') or row['Board']
            key = (name, row[item['reference']])
            if key in bom:
                raise ValueError('Duplicate BOM entry ' + str(key))
            bom[key] = (source, row[item['selection']], row.get('Selection', 'design BOM'))
    for name, ref in sorted(bom):
        if (not board or name == board) and ref not in pcbs.get(name, (None, set()))[1]:
            architecture.append(f'{name}.{ref} missing from PCB')

    # Bind proof to the live selection, inventory and fitted design.
    pcb_hash = {name:digest(pair[0]) for name,pair in pcbs.items()}
    model = root/'mechanical/domino-p4-electronics.FCStd'
    assembly_hash = digest(model) if model.is_file() else None
    def track(key, source, selection, kind, requirement):
        owner = key.split('.')[0]
        interface = cfg['interfaces'].get(key, {})
        related = interface.get('boards', [owner])
        subject = [key, selection, kind, digest(root/source) if (root/source).is_file() else None,
                   [pcb_hash.get(b) for b in related], assembly_hash, interface]
        revision = sha256(json.dumps(subject, sort_keys=True).encode()).hexdigest()
        proof = cfg['evidence'].get(key, {})
        level = proof.get('level', 0)
        if type(level) is not int or level not in range(len(LEVELS)):
            raise ValueError('Invalid evidence level for ' + key)
        if level and not evidence(root, proof):
            issues.append(key + ' missing or changed evidence')
            level = 0
        if level and not all(filled(proof.get(k)) for k in ('revision','result','reviewer')):
            issues.append(key + ' missing qualification details')
            level = 0
        if level and (proof['revision'] != revision or proof['result'] != 'pass'):
            issues.append(key + ' stale revision or unsuccessful result')
            level = 0
        next_check = proof.get('next') or requirement
        uncertainty = proof.get('uncertainty') or 'Unverified ' + LEVELS[min(level+1,4)]
        if level < 4:
            issues.append(key + ' Q' + str(level) + ' ' + next_check)
        components.append(dict(id=key, revision=revision, kind=kind, selection=selection, source=source,
                               level='Q'+str(level), evidence=proof.get('source'),
                               uncertainty=uncertainty if level<4 else proof.get('uncertainty'),
                               next=next_check if level<4 else proof.get('next')))

    for name in sorted(set(designs) | set(pcbs)):
        if board and name != board:
            continue
        path, refs = pcbs.get(name, (None, set()))
        design = designs.get(name, {})
        boards.append(dict(name=name, references=len(refs), sha256=digest(path) if path else None,
                           decision=design.get('decision','missing'), review=design))
        if path is None:
            if not design.get('proposal'):
                architecture.append(name + ' missing PCB')
            issues.append(name + ' no physical board')
        elif digest(path) != design.get('sha256'):
            architecture.append(name + ' unreviewed board revision')
        if design.get('decision') != 'custom justified':
            architecture.append(name + ' pending architecture review')
        for key in ('function','existing','commercial','stock_cable','gap','minimum','justification','reviewer'):
            if not filled(design.get(key)):
                architecture.append(name + ' missing ' + key)
        if not evidence(root, design.get('basis', {})):
            architecture.append(name + ' missing or stale decision source')
        for key in FIT:
            if not filled(design.get('comparison',{}).get(key)):
                architecture.append(name + ' missing comparison for ' + key)
        if 'groups' in design:
            groups = [r for group in design['groups'].values() for r in group]
            if len(groups)!=len(refs) or set(groups)!=refs:
                architecture.append(name + ' function map out of sync')
        for ref in sorted(refs):
            key = name+'.'+ref
            entry = bom.get((name,ref))
            if entry is None:
                if not re.fullmatch(r'H\d+',ref):
                    architecture.append(key + ' absent from BOM')
                entry = (str(path.relative_to(root)),ref,'mounting feature' if ref.startswith('H') else 'missing')
            source, part, kind = entry
            if re.fullmatch(r'H\d+', ref) or ref in design.get('groups',{}).get('Mechanical',[]):
                kind='mounting feature'
            track(key, source, part or ref, kind, 'Check dimensions and installed fit against source revision')
    for key,item in cfg['interfaces'].items():
        if not item['boards'] or set(item['boards']) - designs.keys():
            architecture.append(key+' missing or unregistered interface board')
        if not board or board in item['boards']:
            if not evidence(root,item):
                issues.append(key+' source missing or changed')
            track(key,item['source'],item['selection'],'interface',item['next'])
    cables = None
    if not board:
        cables = p4_cables.audit(model,assembly_hash,cfg['cable_routes'],lambda r:evidence(root,r))
        issues.extend(cables['findings'])
        vendor = cfg['vendor_parts']
        if not evidence(root, vendor):
            issues.append('Mechanical selections changed, reconcile supplier revisions')
        for row in rows(root / vendor['source']):
            key = 'supplier.' + row['file']
            if key in vendor['legacy']:
                continue
            track(key, vendor['source'], row['selection'], 'supplier',
                  'Confirm fitted variant, supplier hash and measured dimensions')
        unknown = set(cfg['evidence']) - {c['id'] for c in components}
        issues.extend('Obsolete evidence '+key for key in sorted(unknown))
    return dict(cables=cables,boards=boards,components=components,architecture=architecture,issues=issues,
                qualified=not (issues or architecture))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--board')
    parser.add_argument('--strict',action='store_true')
    parser.add_argument('--architecture',action='store_true')
    parser.add_argument('--json',action='store_true')
    args=parser.parse_args(argv)
    try:
        result=inspect(board=args.board)
    except (OSError,ValueError,KeyError,TypeError,AttributeError,csv.Error) as error:
        print('Invalid review register:',error,file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result,indent=2))
    else:
        for b in result['boards']:
            print(b['name'],b['references'],'references,',b['decision'])
        print('Architecture findings',len(result['architecture']))
        print('Manufacturing findings',len(result['issues']))
        if result['cables']:
            print('Cable candidates',len(result['cables']['candidates']),'findings',len(result['cables']['findings']))
        for message in result['architecture'][:5]:
            print(message)
        for c in result['components']:
            if c['kind']=='interface':
                print(c['id'],c['level'],c['next'])
        print('Use --json for the complete register. No release authorization.')
    return int(args.strict and (bool(result['architecture']) if args.architecture else not result['qualified']))


if __name__=='__main__':
    raise SystemExit(main())
