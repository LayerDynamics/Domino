"""Check the whole electronics tree with KiCad's normally ignored rules enabled."""
import argparse
import collections
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / 'electronics'


def inventory(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file() and
            (p.suffix in ('.kicad_sch', '.kicad_pcb', '.kicad_pro', '.kicad_mod',
                          '.kicad_sym', '.kicad_dru') or p.name.endswith('-lib-table'))}


def check(path):
    board = path.suffix == '.kicad_pcb'
    kind = 'drc' if board else 'erc'
    report = path.with_suffix('.'+kind+'.json')
    args = ['kicad-cli', 'pcb' if board else 'sch', kind,
            '--format', 'json', '--severity-all', '-o', str(report)]
    if board:
        args += ['--refill-zones', '--all-track-errors', '--schematic-parity']
    with report.with_suffix('.log').open('w') as log:
        subprocess.run(args + [str(path)], stdout=log, stderr=subprocess.STDOUT, check=True)
    result = json.loads(report.read_text())
    if board:
        findings = [r for group in ('violations', 'unconnected_items', 'schematic_parity')
                    for r in result[group]]
    else:
        if not result['sheets']:
            raise ValueError(f'No schematic sheets in {report}')
        findings = [r for sheet in result['sheets'] for r in sheet['violations']]
    counts = collections.Counter(r['type'] for r in findings)
    for rule in result.get('ignored_checks', []):
        counts['ignored '+rule['key']] += 1
    print(path.name, kind, len(findings), dict(counts), flush=True)
    return sum(counts.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, help='Fresh directory under ~/.domino')
    out = parser.parse_args().out.resolve()
    if not out.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()) or out.is_relative_to(ROOT):
        raise ValueError('Keep audit copies outside the repository under ~/.domino')
    out.mkdir(parents=True, exist_ok=False)
    initial = inventory(TREE)
    work = out/'electronics'
    shutil.copytree(TREE, work, ignore=shutil.ignore_patterns('*.lck', '*.kicad_prl','__pycache__'))
    if inventory(work) != initial:
        raise RuntimeError('Copy differs from source')
    (out/'sources.json').write_text(json.dumps(initial, indent=2))
    projects = sorted(work.rglob('*.kicad_pro'))
    jobs = []
    for project in projects:
        data = json.loads(project.read_text())
        rules = data.setdefault('board', {}).setdefault('design_settings', {}).setdefault('rule_severities', {})
        for name in ('missing_courtyard','track_not_centered_on_via','tuning_profile_track_geometries',
                     'footprint_filters_mismatch','footprint_type_mismatch'):
            rules.setdefault(name, 'warning')
        erc = data.setdefault('erc', {}).setdefault('rule_severities', {})
        for name in ('single_global_label','four_way_junction','simulation_model_issue','footprint_filter'):
            erc.setdefault(name, 'warning')
        for group in (rules, erc):
            for key in group:
                if group[key] == 'ignore':
                    group[key] = 'warning'
        project.write_text(json.dumps(data, indent=2))
        jobs.append(project.with_suffix('.kicad_sch'))
        pcb = project.with_suffix('.kicad_pcb')
        if pcb.exists():
            jobs.append(pcb)
        elif project.stem != 'DominoP4':
            raise ValueError(f'Missing board for {project}')
    manifest = json.loads((ROOT/'docs/engineering/p4-board-inventory.json').read_text())
    expected = {work/(name+'.kicad_pro') for name in [*manifest['installed'],manifest['system']]}
    if len(expected)!=14 or set(projects)!=expected or set(work.rglob('*.kicad_pcb')) != {p for p in jobs if p.suffix=='.kicad_pcb'}:
        raise ValueError('Incomplete project coverage')
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        failures = sum(pool.map(check, jobs))
    if inventory(TREE) != initial:
        raise RuntimeError('Source changed during audit')
    print(f'projects={len(projects)} jobs={len(jobs)} findings={failures}')
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
