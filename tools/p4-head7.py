"""Static head placement experiment. Run with FreeCAD's bin/python -B, --out under ~/.domino.
Requires sexpdata on PYTHONPATH.
The source assembly and KiCad designs are read only. No routing or cable generation.
"""
import sys
sys.path.insert(0, '/Applications/FreeCAD-26.3RC1.app/Contents/Resources/lib')
import FreeCAD as App
import Part

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import zipfile

import sexpdata

ROOT = Path(__file__).resolve().parents[1]
ASSEMBLY = 'mechanical/domino-p4-electronics.FCStd'
SOURCES = {
    ASSEMBLY: 'be45e27c22da170f1d81d30d26c80e1fb1661f4346623e548b34e56cd7c8780e',
    'CurrentBoard': '2b9dcb36d1b5f17fcb63f6deaa9079396b6f3bf91b53ff50ffa3ec4e65585bcd',
    'HeadBoard': '395c5e50ac59a9de3f92f15f2141aa46f0ac5aefaaeb4b345ff3ee2635a39800',
    'Panel51': 'c468f65f7b77a5763f34ecd114b7bc715cb22af97dc85bc67800ec92bd7e9fdf',
}
BOARDS = {'CurrentBoard': 'Head/OptionA/CT155/CT155',
          'HeadBoard': 'Head/OptionA/HeadAKeyed', 'Panel51': 'Power/Panel51/Panel51'}
DROP = {'J156': [10], 'J209': [24], 'J207': [25], 'J51': list(range(6, 11)), 'J53': [28]}
MULTIPLE = {'J157': 8, 'J206': 5, 'J51': 5, 'U51': 16, 'F51': 3}
V = App.Vector
HEAD_SHIFT = {'J201':(0,-5.5), 'J203':(0,-5.5), 'J204':(0,-5.5), 'J202':(0,-5.5),
              'J206':(-9,0), 'C201':(5,0), 'J208':(17,-16)}
SITES = {'H201':(-39.5,-30), 'H51':(-27,6), 'TP201':(-73,-31.7),
         'TP202':(-75,-31.7), 'TP51':(-31,-5), 'TP52':(-33,-5)}
MOVES = {'CurrentBoard': App.Placement(),
         'HeadBoard': App.Placement(V(-271, -73, 240.45), App.Rotation(V(1,-1,1), -120)),
         'Panel51': App.Placement(V(-57,-12,37.575), App.Rotation(V(0,0,1), 180)),
         'J52': App.Placement(V(-27,-11,37.575), App.Rotation())}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def children(node, kind):
    return [a for a in node if isinstance(a,list) and str(a[0]) == kind]


def coords(board, x, y):
    if board == 'CurrentBoard':
        return V(5.66944+x, -33.4573+y, 197.195)
    if board == 'HeadBoard':
        return V(-165+x, 43.255, 331-y)
    return V(-116+x, 102-y, 159.62)


def load_shape(archive, name):
    s = Part.Shape()
    s.importBrepFromString(archive.read(name+'.Shape.brp').decode())
    return s.Solids


def moved(shape, placement):
    placed = shape.copy()
    placed.Placement = placement.multiply(shape.Placement)
    return placed


def collect(archive):
    components, manifest, dropped = {}, {}, {}
    for name, path in BOARDS.items():
        solids = load_shape(archive, name)
        if name == 'CurrentBoard':
            ct_board = solids[-1]
        data = (ROOT/'electronics/DominoP4'/(path+'.kicad_pcb')).read_bytes()
        require(hashlib.sha256(data).hexdigest() == SOURCES[name], 'Reconcile solid map for '+name)
        index = 0
        for fp in children(sexpdata.loads(data.decode()), 'footprint'):
            ref, value = [a[2] for a in children(fp,'property')[:2]]
            count = MULTIPLE.get(ref, 1) if children(fp,'model') else 0
            ids = list(range(index, index+count))
            index += count
            if ref in DROP:
                dropped[ref] = ids
                continue
            require(ref not in manifest, 'Duplicate '+ref)
            move = MOVES['J52' if ref == 'J52' else name]
            if ref in HEAD_SHIFT:
                move = App.Placement(move.Base+V(*HEAD_SHIFT[ref],0), move.Rotation)
            if ref == 'J208':
                components['SenseADCPlug'] = moved(load_shape(archive,'SenseADCPlug')[0],move)
            fx, fy, *angle = children(fp,'at')[0][1:]
            if ref in SITES:
                origin = move.multVec(coords(name,fx,fy))
                shift = V(*SITES[ref],origin.z)-origin
                move = App.Placement(move.Base+shift,move.Rotation)
            theta = -math.radians(angle[0] if angle else 0)
            c, s = math.cos(theta), math.sin(theta)
            drills = []
            for pad in children(fp,'pad'):
                for drill in children(pad,'drill'):
                    dx, dy = children(pad,'at')[0][1:3]
                    pt = move.multVec(coords(name, fx+c*dx-s*dy, fy+s*dx+c*dy))
                    drills.append([pt.x, pt.y, drill[1]])
            manifest[ref] = dict(source=name, value=value, solids=ids, drills=drills,
                                 xyz=list(move.multVec(coords(name,fx,fy))))
            if count:
                components[ref] = Part.makeCompound([moved(solids[i],move) for i in ids])
                x,y,_ = manifest[ref]['xyz']
                bb = components[ref].BoundBox
                require(max(x-bb.XMax,bb.XMin-x,y-bb.YMax,bb.YMin-y)<0.05,
                        'Component outside footprint origin '+ref)
        require(index == len(solids)-1, 'Population mismatch '+name)
    require(dropped == DROP and len(manifest) == 131 and len(components) == 122, str(dropped))
    require(set(manifest)-set(components) ==
            set('TP51 TP52 TP201 TP202 H1551 H1552 H51 H52 H201 H202'.split()), 'Missing model')
    for name, i in [('PanelGuide',0), ('PanelPlugKey',0), ('DSIPower',1)]:
        components[name] = moved(load_shape(archive,name)[i], MOVES['J52'])
    return ct_board, components, manifest


def substrate(ct, manifest):
    # Match the native CT substrate dielectric. Copper and vias require the new layout.
    face = Part.Face(max(ct.Faces,key=lambda f:f.Area).OuterWire)
    z, h = ct.BoundBox.ZMin, ct.BoundBox.ZLength
    face.translate(V(0,0,z-face.BoundBox.ZMin))
    edge = ct.BoundBox.XMin
    wing = Part.makeBox(61,43,h,V(edge-61,-33,z))
    wing = wing.cut(Part.makeBox(19,9,h+2,V(edge-18,-21,z-1)))
    wing = wing.cut(Part.makeBox(5,10,h+2,V(-79,1,z-1)))
    board = face.extrude(V(0,0,h)).fuse(wing).removeSplitter()
    require(len(board.Solids)==1, str(board.BoundBox))
    cutters = []
    for ref, entry in manifest.items():
        for x,y,d in entry['drills']:
            cyl = Part.makeCylinder(d/2,h+2,V(x,y,z-1))
            require(abs(board.common(cyl).Volume-math.pi*d*d*h/4)<1e-5, f'Unsupported drill {ref} {x},{y}')
            cutters.append(cyl)
    drilled = board.cut(Part.makeCompound(cutters))
    expected = board.Volume - sum(c.Volume*h/(h+2) for c in cutters)
    require(abs(drilled.Volume-expected)<1e-4 and drilled.isValid() and len(drilled.Solids)==1,
            'Drilled substrate failed')
    return drilled, len(cutters)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    out = parser.parse_args().out.expanduser().resolve()
    require(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() in out.parents, 'Use a private output directory')
    out.mkdir(parents=True, exist_ok=True)
    target = out/'Head7.FCStd'
    require(hashlib.sha256((ROOT/ASSEMBLY).read_bytes()).hexdigest()==SOURCES[ASSEMBLY],
            'Reconcile native solid identities before using this revision')
    with zipfile.ZipFile(ROOT/ASSEMBLY) as archive:
        ct, shapes, refs = collect(archive)
        head = load_shape(archive, 'HeadBoard')
        baseline = {r:head[refs[r]['solids'][0]].common(head[-1]).Volume
                    for r in ('J201','J204','J205')}
    shapes['Substrate'], holes = substrate(ct,refs)
    doc = App.newDocument('Head7')
    for ref, shape in shapes.items():
        obj = doc.addObject('Part::Feature',ref)
        obj.Label = ref
        obj.Shape = shape
    doc.recompute()
    doc.saveAs(str(target))
    App.closeDocument(doc.Name)
    reopened = App.openDocument(str(target))
    saved = {o.Label:o.Shape for o in reopened.Objects}
    require(saved.keys()==shapes.keys(), 'Readback population mismatch')
    for ref, shape in shapes.items():
        actual = saved[ref]
        require(len(actual.Solids)==len(shape.Solids) and abs(actual.Volume-shape.Volume)<1e-4
                and all((u.CenterOfMass-v.CenterOfMass).Length<1e-5 for u,v in zip(actual.Solids,shape.Solids)), 'Readback mismatch '+ref)
    for ref, entry in refs.items():
        if entry['solids']:
            continue
        x,y,_ = entry['xyz']
        axis = Part.makeLine(V(x,y,185),V(x,y,215))
        entry['nearest_body_axis_distance_mm'] = min(
            (axis.distToShape(shape)[0], name) for name,shape in saved.items() if name!='Substrate')
        radius = 0.5 if ref.startswith('TP') else entry['drills'][0][2]/2
        require(entry['nearest_body_axis_distance_mm'][0]>radius, 'Site covered '+ref)
    overlaps = []
    for i,(a,sa) in enumerate(saved.items()):
        for b in list(saved)[:i]:
            if sa.BoundBox.intersect(saved[b].BoundBox):
                volume = sa.common(saved[b]).Volume
                if abs(volume)>1e-6:
                    overlaps.append([a,b,volume])
    result = dict(inputs=SOURCES, generator=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  output=hashlib.sha256(target.read_bytes()).hexdigest(), dropped=DROP,
                  footprint_count=len(refs), modeled_refs=len(set(refs)&set(shapes)), holes=holes,
                  component_solids=sum(len(saved[r].Solids) for r in refs if r in saved),
                  substrate_mm3=saved['Substrate'].Volume, intersections_mm3=overlaps,
                  original_head_pin_intersections_mm3=baseline,
                  static_clearance='BLOCKED' if overlaps else 'No overlaps detected above 1e-6 mm3',
                  limits='Source solids only. No copper, vias, TP bodies, full cable paths, supports, or installed validation.')
    print(json.dumps(result,indent=2))
    result['footprints'] = refs
    (out/'Head7.json').write_text(json.dumps(result,indent=2)+'\n')
    App.closeDocument(reopened.Name)
    require(holes==58 and result['component_solids']==149, 'Check population')
    require(len(overlaps)==3 and all(a=='Substrate' and b in baseline and
            abs(v-baseline[b])<1e-6 for a,b,v in overlaps),
            'Interferences changed from the original end-pin baseline')


if __name__ == '__main__':
    main()
