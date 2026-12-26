"""Re-export both native boards, mount, reopen and check the P52 assembly."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import p4
import p4_power52_links

POWER = p4.ROOT/'electronics/DominoP4/Power'
CLI = shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
NAMES = ('Motor51','Startup51')


def run(args, log, **env):
    with log.open('w') as stream:
        proc = subprocess.run(args, env={**os.environ,**env}, cwd=p4.ROOT,
                              stdout=stream,stderr=subprocess.STDOUT)
    if proc.returncode:
        print(log.read_text()[-1600:],flush=True)
        proc.check_returncode()
    return log.read_text()


def inventory(name):
    folder = POWER/name
    return {str(f.relative_to(folder)):p4.digest(f) for f in sorted(folder.rglob('*'))
            if f.is_file() and f.suffix.lower() in
            {'.kicad_pcb','.kicad_pro','.kicad_dru','.kicad_sch','.kicad_sym',
             '.kicad_mod','.step','.stp'} and not f.name.startswith('~')}


def export(name, folder):
    initial = inventory(name)
    pcb = POWER/name/(name+'.kicad_pcb')
    sch = pcb.with_suffix('.kicad_sch')
    step = folder/(name+'.step')
    xml = folder/(name+'.xml')
    if not pcb.is_file() or not sch.is_file():
        raise FileNotFoundError(name+' needs a saved PCB and schematic')
    errors=[]
    for stage,src,options in [('erc',sch,[]),('drc',pcb,['--refill-zones','--all-track-errors','--schematic-parity'])]:
        report = folder/(name+'.'+stage+'.json')
        run([CLI,'sch' if stage=='erc' else 'pcb',stage,*options,'--format','json','-o',report,src],
            report.with_suffix('.log'))
        data=json.loads(report.read_text())
        issues = ([v for sheet in data['sheets'] for v in sheet['violations']] if stage=='erc'
                  else data['violations']+data['unconnected_items']+data['schematic_parity'])
        failures=[v for v in issues if v.get('severity')!='warning']
        if failures:
            errors.append(stage+' errors or exclusions')
        print(name,stage.upper(),len(failures),'errors or exclusions',len(issues)-len(failures),
              'warnings', flush=True)
    run([CLI,'sch','export','netlist','--format','kicadxml','-o',xml,sch],folder/(name+'.xml.log'))
    pos=folder/(name+'.pos')
    run([CLI,'pcb','export','pos','--units','mm','--format','csv','-o',pos,pcb],folder/(name+'.pos.log'))
    p4_power52_links.verify_silk(pcb,pos)
    comps=ET.parse(xml).findall('./components/comp')
    refs={c.get('ref') for c in comps}
    if not refs or len(refs)!=len(comps):
        raise ValueError('Missing or duplicate references')
    raw=pcb.read_text()
    if not re.search(r'\(segment\s',raw):
        errors.append('no traces')
    models=set()
    for block in re.split(r'\(footprint\s+"',raw)[1:]:
        ref=re.search(r'\(property\s+"Reference"\s+"([^"]+)"',block)
        if ref and re.search(r'\(model\s+"',block):
            models.add(ref[1])
    missing=sorted(refs-models)
    print(name,'references',len(refs),'without model',missing,flush=True)
    if any(not re.fullmatch(r'(H|MH|TP)\d+',ref) for ref in missing):
        errors.append('missing population')
    log=run([CLI,'pcb','export','step','--subst-models','-o',step,pcb],folder/(name+'.step.log'))
    if re.search(r'(?im)^(error|failed)|cannot find|not found|could not load',log):
        errors.append('inspect STEP diagnostics')
    if inventory(name)!=initial:
        raise RuntimeError('Design changed during export')
    report=dict(pcb=p4.digest(pcb),step=p4.digest(step),sources=initial,errors=errors,missing=missing)
    (folder/(name+'.json')).write_text(json.dumps(report,indent=2))
    return errors


def compare(before,after,*,refresh=False):
    def log(path,kind):
        files=list(path.glob(kind+'/*/'+kind+'.log'))
        if len(files)!=1:
            raise ValueError((kind,files))
        return files[0].read_text().splitlines()
    def gaps(lines):
        return {s.rsplit(' ',1)[0]:float(s.rsplit(' ',1)[1]) for s in lines if s.startswith('gap_mm ')}
    if refresh:
        # Each independent motion partition must actually include both fitted
        # boards and their surrounding hardware, even when checking a subset.
        def coverage(root):
            lines=log(root,'motion')
            fixed=[row.split(' fixed test ')[1] for row in lines if ' fixed test ' in row]
            if not fixed or any(repr(name+suffix) not in row for row in fixed
                                for name in NAMES for suffix in ('','Entry','AM2','BM2')):
                raise ValueError('Missing fitted assembly from motion checks')
            return set(fixed)
        if coverage(before)!=coverage(after):
            raise ValueError('Motion target inventory changed')
    a,b=(gaps(log(d,'motion')) for d in (before,after))
    if len(a)!=1220 or a.keys()!=b.keys():
        raise ValueError('Gap coverage changed')
    print('Matched gaps',len(a),'max absolute delta',max(abs(b[k]-a[k]) for k in a))
    if any(b[k]<a[k]-1e-5 for k in a):
        raise ValueError('Lost clearance')
    hits=[{s for s in log(d,'static') if s.startswith('HIT ')} for d in (before,after)]
    print('Added static hits',hits[1]-hits[0],'retired',hits[0]-hits[1])
    if hits[1]-hits[0]:
        raise ValueError('New static collision')


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path,help='Power51.FCStd from the keyed trial')
    cli.add_argument('out',type=Path,help='New run under ~/.domino')
    cli.add_argument('--refresh',action='store_true',help='Update fitted boards from Power52 and compare against its checks')
    cli.add_argument('--export-only',action='store_true')
    cli.add_argument('--filter54',action='store_true',help='Fit revision C to Power53')
    cli.add_argument('--baseline-checks',type=Path)
    args=cli.parse_args()
    args.refresh |= args.filter54
    source=args.source.resolve()
    out=args.out.resolve()
    if not out.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()) or out.is_relative_to(p4.ROOT):
        raise ValueError('Use an isolated output directory under ~/.domino')
    out.mkdir(parents=True,exist_ok=False)
    errors={n:export(n,out) for n in NAMES}
    print('Board findings',errors,flush=True)
    p4_power52_links.verify(out/"Motor51.xml",out/"Startup51.xml",protected=args.refresh)
    if any(errors.values()) or args.export_only:
        return int(any(errors.values()))
    revision='54' if args.filter54 else '53' if args.refresh else '52'
    if args.refresh:
        run([CLI,'pcb','export','step','--no-board-body','--component-filter','D702',
             '--subst-models','-o',out/'D702.step',POWER/'Motor51/Motor51.kicad_pcb'],
            out/'D702.log')
    if args.filter54:
        run([CLI,'pcb','export','step','--no-board-body','--component-filter','D703',
             '--subst-models','-o',out/'D703.step',POWER/'Motor51/Motor51.kicad_pcb'],
            out/'D703.log')
    p4.MODEL=out/('Power'+revision+'.FCStd')
    p4.HOME=out/'checks'
    (out/'home').mkdir()
    result=run([p4.FC/'freecadcmd',p4.TOOLS/'p4-power52.FCMacro'],out/'build.log',
               P4_FILTER54=str(int(args.filter54)),P4_REFRESH=str(int(args.refresh)),P4_MODEL=str(source),P4_OUT=str(out),FREECAD_USER_HOME=str(out/'home'))
    if not p4.MODEL.exists() or 'PASS reopened P'+revision+' '+p4.digest(p4.MODEL) not in result:
        raise ValueError(out/'build.log')
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures={k:pool.submit(p4.check,k,True) for k in
                 ('motion','cables','static','installation','layout','service','prints')}
        status={k:f.result() for k,f in futures.items()}
    print(status,flush=True)
    for name in NAMES:
        saved=json.loads((out/(name+'.json')).read_text())
        if inventory(name)!=saved['sources'] or p4.digest(out/(name+'.step'))!=saved['step']:
            raise ValueError(name+' changed, rebuild')
    baseline=args.baseline_checks or source.parent/'checks'
    compare(baseline,p4.HOME,refresh=args.refresh)
    if args.refresh and not status['motion']:
        import p4_motor_clearance
        p4_motor_clearance.measure(out,source,p4.MODEL,CLI,p4.FC/'freecadcmd',
                                   POWER/'Motor51/Motor51.kicad_pcb',run,baseline,args.filter54)
    return int(any(status.values()))


if __name__=='__main__':
    sys.exit(main())
