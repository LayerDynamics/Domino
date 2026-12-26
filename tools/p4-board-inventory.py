"""Check the selected P4 configuration against freshly exported KiCad solids."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
ECAD = ROOT / "electronics"
MANIFEST = ROOT / "docs/engineering/p4-board-inventory.json"
REVIEW = MANIFEST.with_name("p4-review.json")
MODEL = ROOT / "mechanical/domino-p4-electronics.FCStd"
STRICT = ROOT / "tools/p4-kicad-strict.py"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    files = [MODEL, MANIFEST, REVIEW, STRICT, Path(__file__).resolve()]
    files.extend(p for p in ECAD.rglob("*") if p.is_file() and (
        p.suffix.lower() in {".kicad_pcb", ".kicad_pro", ".kicad_sch", ".step", ".stp", ".wrl",
                             ".kicad_sym", ".kicad_mod", ".kicad_dru"} or p.name.endswith("-lib-table")))
    return {str(p.relative_to(ROOT)): digest(p) for p in sorted(files)}


def inventory(config):
    installed = set(config["installed"])
    systems = {config["system"]}
    projects = installed | systems
    targets = [row[0] for row in config["installed"].values()]
    issues = []
    if (len(targets) != len(set(targets)) or len(projects) != len(installed)+1
            or not {"Panel51", "HeadBoard", "CurrentBoard", "Motor51", "Startup51"} <= set(targets)):
        issues.append("Duplicate, conflicting or missing configuration roles")
    for extension, expected in ((".kicad_pro", projects),
                                (".kicad_sch", projects | set(config["sheets"])),
                                (".kicad_pcb", installed)):
        actual = {str(p.relative_to(ECAD).with_suffix("")) for p in ECAD.rglob("*"+extension)}
        for p in sorted(expected - actual):
            issues.append("Missing "+p+extension)
        for p in sorted(actual - expected):
            issues.append("Unclassified "+p+extension)
    return issues


def population(board):
    # Board-only features have no added package volume.
    gaps = []
    footprints = board.read_text().split('(footprint "')[1:]
    if not footprints:
        gaps.append("no footprints")
    for fp in footprints:
        key = fp.split('"', 1)[0]
        if key.startswith(("MountingHole:MountingHole_", "TestPoint:TestPoint_Pad_",
                           "Domino:Castellated_")):
            continue
        ref = re.search(r'\(property "Reference" "([^"]+)"', fp)
        models = fp.split('(model "')[1:]
        if not ref or not models or any(re.search(r'\(hide yes\)', m) for m in models):
            gaps.append((ref[1] if ref else "?")+" "+key)
    return gaps


def export(cli, board, out, name, options=()):
    step = out / (name+".step")
    proc = subprocess.run([cli, "pcb", "export", "step", "--subst-models", *options,
                           "-o", step, board], cwd=ROOT, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (out / (name+".log")).write_text(proc.stdout)
    issues = [name+" "+s for s in proc.stdout.splitlines()
              if re.search("not found|missing|failed|warning|cannot |^error", s, re.I)]
    if proc.returncode or not step.is_file() or not step.stat().st_size or "created." not in proc.stdout:
        issues.append(f"{name} STEP producer failed or incomplete rc={proc.returncode}")
    return issues


def solid_signature(s):
    b = s.optimalBoundingBox(False)
    geometry = [s.Volume, s.Area, *s.CenterOfMass, b.XMin, b.YMin, b.ZMin,
                b.XMax, b.YMax, b.ZMax]
    vertices = [tuple(v.Point) for v in s.Vertexes]
    # Sort by location first. Equal SC70 face areas straddle the rounding
    # boundary after STEP to BREP conversion. Compare every value as before.
    faces = [(*f.CenterOfMass, f.Area) for f in s.Faces]
    edges = [e.Length for e in s.Edges]
    for records in (vertices, faces):
        for row in sorted(records, key=lambda r: tuple(round(x,5) for x in r)):
            geometry.extend(row)
    return [len(vertices), len(faces), len(edges), *geometry, *sorted(edges)]


def compare(reference, installed):
    a, b = reference.Solids, installed.Solids
    if len(a) < 2 or len(a) != len(b):
        raise ValueError(f"expected {len(a)} populated solids, installed {len(b)}")
    if not reference.isValid() or not installed.isValid():
        raise ValueError("invalid board geometry")
    candidates = [solid_signature(s) for s in b]
    for index, solid in enumerate(a):
        wanted = solid_signature(solid)
        for j, found in enumerate(candidates):
            if len(wanted) == len(found) and all(abs(x-y) < 1e-5 for x,y in zip(wanted, found)):
                candidates.pop(j)
                break
        else:
            raise ValueError(f"unmatched solid {index} at {solid.CenterOfMass}")


def normalize_motor(shape, out, Part):
    # Same two internal CFP3 paint unions as p4-power52.FCMacro.
    for ref in ("D702", "D703"):
        diode = Part.read(str(out/(ref+".step"))).Solids
        if len(diode) != 4:
            raise ValueError(ref+" unexpected package")
        solids = list(shape.Solids)
        body, mark = max(diode, key=lambda s:s.Volume), min(diode, key=lambda s:s.Volume)
        for expected in (body, mark):
            hits = [i for i, s in enumerate(solids)
                    if (s.CenterOfMass-expected.CenterOfMass).Length < 1e-6
                    and abs(s.Volume-expected.Volume) < 1e-7
                    and abs(s.common(expected).Volume-expected.Volume) < 1e-7]
            if len(hits) != 1:
                raise ValueError(ref+" ambiguous solid")
            solids.pop(hits[0])
        if abs(body.common(mark).Volume-.00591890353) > 1e-7:
            raise ValueError(ref+" changed overlap")
        shape = Part.makeCompound(solids+[body.fuse(mark)])
    return shape


def inspect(out):
    import FreeCAD as App
    import Part
    config = json.loads(MANIFEST.read_text())
    # Equal volume, area, centroid and axis histograms, different drill pattern.
    def drill(diagonal):
        plate = Part.makeBox(10,10,1)
        for x in (2,8):
            y = x if diagonal else 10-x
            plate = plate.cut(Part.makeCylinder(.5,1,App.Vector(x,y,0)))
        return Part.makeCompound([plate,Part.makeBox(1,1,1,App.Vector(12,0,0))])
    try:
        compare(drill(True),drill(False))
    except ValueError as exc:
        if 'unmatched' not in str(exc):
            raise
    else:
        raise RuntimeError('missed exchanged drill positions')
    doc = App.openDocument(str(MODEL))
    passed, errors = {}, []
    names = [row[0] for row in config["installed"].values()]
    other = []
    for obj in doc.Objects:
        if obj.Name in names or not hasattr(obj, "Shape"):
            continue
        if (any(re.fullmatch(re.escape(n)+r"\d*", obj.Name) for n in names+config["forbidden"])
                or re.search(r"(Board|PCB)\d*$", obj.Name) or re.search(r"\bPCB\b", obj.Label)):
            errors.append("Unexpected board or obsolete feature "+obj.Name)
        elif not obj.Shape.isNull() and len(obj.Shape.Solids) > 1:
            other.append((obj.Name, obj.Shape))
    for path, (target, xyz, ypr) in config["installed"].items():
        name = Path(path).name
        try:
            obj = doc.getObject(target)
            if not obj or not obj.Visibility or obj.Shape.isNull():
                raise ValueError("absent, hidden or empty "+target)
            if re.search(r"Q0|envelope|placeholder", obj.Label, re.I):
                raise ValueError("unresolved "+obj.Label)
            step = out / (name+".step")
            if not step.is_file():
                raise ValueError("no current export")
            fresh = Part.read(str(step))
            if name == "Motor51":
                fresh = normalize_motor(fresh, out, Part)
            fresh.Placement = App.Placement(App.Vector(*xyz), App.Rotation(*ypr))
            compare(fresh, obj.Shape)
            for extra_name, extra in other:
                if (len(extra.Solids) == len(fresh.Solids)
                        and abs(extra.Volume-fresh.Volume) < 1e-5 and abs(extra.Area-fresh.Area) < 1e-5):
                    errors.append("Possible duplicate of "+target+" in "+extra_name)
            passed[name] = len(fresh.Solids)
        except Exception as exc:
            errors.append(name+" "+str(exc))
            traceback.print_exc()
    App.closeDocument(doc.Name)
    (out/"geometry.json").write_text(json.dumps(dict(matches=passed, errors=errors), indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new directory under ~/.domino")
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()) or out.is_relative_to(ROOT):
        parser.error("Use a new directory under ~/.domino outside the checkout")
    out.mkdir(parents=True, exist_ok=False)
    initial = sources()
    (out/"inputs.json").write_text(json.dumps(initial, indent=2))
    config = json.loads(MANIFEST.read_text())
    issues = inventory(config)
    reviewed = json.loads(REVIEW.read_text())["boards"]
    cli = shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    for path in config["installed"]:
        board = ECAD / (path+".kicad_pcb")
        if not board.is_file():
            continue
        name = board.stem
        if reviewed.get(name, {}).get("sha256") != digest(board):
            issues.append(name+" missing or stale review revision")
        issues.extend(name+" missing model "+r for r in population(board))
        issues.extend(export(cli, board, out, name))
        if name == "Motor51":
            for ref in ("D702", "D703"):
                issues.extend(export(cli, board, out, ref, ("--no-board-body", "--component-filter", ref)))
    macro = out/"inventory.FCMacro"
    macro.write_text("import runpy, pathlib\n"
                     f"runpy.run_path({str(Path(__file__).resolve())!r})['inspect'](pathlib.Path({str(out)!r}))\n")
    fc = Path(os.getenv("FREECAD_BIN_DIR", "/Applications/FreeCAD-26.3RC1.app/Contents/Resources/bin"))
    (out/"home").mkdir()
    with (out/"freecad.log").open("w") as log:
        subprocess.run([fc/"freecadcmd", macro], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                       env=dict(os.environ, FREECAD_USER_HOME=str(out/"home")), check=True)
    result = json.loads((out/"geometry.json").read_text())
    issues.extend(result["errors"])
    for name, count in result["matches"].items():
        print("Geometry match", name, count, "solids")
    if set(result["matches"]) != {Path(p).name for p in config["installed"]}:
        issues.append("Incomplete installed set")
    if not issues:
        jobs = 2*len(config["installed"])+1
        strict = subprocess.run([sys.executable, "-B", STRICT, out/"strict"], cwd=ROOT,
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                env=dict(os.environ, PATH=str(Path(cli).parent)+os.pathsep+os.environ["PATH"]))
        (out/"strict.log").write_text(strict.stdout)
        marker = f"projects={(jobs+1)//2} jobs={jobs} findings=0"
        if strict.returncode or marker not in strict.stdout.splitlines():
            issues.append("Strict KiCad ERC, DRC or parity failed. Inspect strict.log")
    if sources() != initial:
        issues.append("Inputs changed during comparison")
    print("Evidence", out)
    for error in issues:
        print("FAIL", error)
    if issues:
        return 1
    print("PASS P4 installed PCB inventory", len(result["matches"]), initial[str(MODEL.relative_to(ROOT))])
    return 0


if __name__ == "__main__":
    sys.exit(main())
