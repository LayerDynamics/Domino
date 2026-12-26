"""Millimetre-scale unpowered profile fixture. Print flat. No support needed."""
from pathlib import Path
import manifold3d as m
import trimesh

out = Path(__file__).parent
T = 4
def block(w,h,x=0,y=0):
    return m.Manifold.cube((w,h,T),center=True).translate((x,y,T/2))

def disk(r,x=0,y=0,extra=0):
    return m.Manifold.cylinder(T+2*extra,r,quality=64).translate((x,y,-extra))

def bore(x,y,d=3.4):
    return disk(d/2,x,y,1)

def export(name,solid):
    assert solid.status()==m.Error.NoError
    mesh=solid.to_mesh()
    part=trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts)
    part.apply_translation(-part.bounds[0])
    path=out/(name+'.stl')
    part.export(path)
    check=trimesh.load_mesh(path)
    graph=[set() for _ in check.vertices]
    for a,b in check.edges:
        graph[a].add(b)
        graph[b].add(a)
    seen=set()
    stack=[0]
    while stack:
        v=stack.pop()
        if v not in seen:
            seen.add(v)
            stack.extend(graph[v]-seen)
    assert check.is_volume and len(seen)==len(graph)
    print(name,check.extents,round(check.volume/1000,2),'cm3')

link=block(68,16,34)+disk(8)+disk(8,68)-bore(0,0)-bore(68,0)
export('link-print-two',link)
# Torso from x=-63 to +63. Front edge is on right. Origin at desk.
torso=block(126,96,0,48)-block(92,32,0,98)-bore(34,68)
torso-=block(83,51,-10,35)
export('torso',torso)
head=block(86,102)-bore(0,0)-block(26,80,-24)-block(22,80,21)
head-=block(9,89.48,43)
export('head',head)
coupon=block(42,12)
for x,d in zip((-14,0,14),(3.2,3.4,3.6)):
    coupon-=bore(x,0,d)
coupon-=disk(2,-21,6)
export('hole-gauge',coupon)

# Arrange separate shells with a 6 mm minimum XY gap.
pieces=[]
for name,x,y in [('torso',0,0),('head',132,0),('link-print-two',0,108),
                 ('link-print-two',90,108),('hole-gauge',0,130)]:
    piece=trimesh.load_mesh(out/(name+'.stl'))
    piece.apply_translation((x,y,0))
    for other in pieces:
        assert any(piece.bounds[0,:2] >= other.bounds[1,:2]+6)
    pieces.append(piece)
plate=trimesh.util.concatenate(pieces)
plate.export(out/'domino-fit-plate.stl')
result=trimesh.load_mesh(out/'domino-fit-plate.stl')
assert result.is_volume and len(result.faces)==sum(len(p.faces) for p in pieces)
print('plate',result.extents,round(result.volume/1000,2),'cm3')
