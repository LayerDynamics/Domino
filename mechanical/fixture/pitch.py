"""Passive side-view pivot selector and separate servo space claim, in mm."""
from pathlib import Path
import manifold3d as m
import trimesh

def box(w,h,t,x=0,y=0):
    return m.Manifold.cube((w,h,t),center=True).translate((x,y,t/2))

def export(name,obj):
    mesh=obj.to_mesh()
    part=trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts)
    part.apply_translation(-part.bounds[0])
    path=Path(__file__).with_name(name+'.stl')
    part.export(path)
    result=trimesh.load_mesh(path)
    assert result.is_volume
    print(name,result.extents)

# Preserve R3 torso, head dimensions and screen witness edge.
head=box(86,102,4)-box(9,89.48,6,43)
for y in (-26,26):
    head-=box(68,36,6,-2,y)
for x in range(-20,21,5):
    head-=m.Manifold.cylinder(6,1.7,quality=64).translate((x,0,-1))
# Index the central hole with a shallow notch on the bridge.
head-=box(2,3,6,0,8)
export('pitch-selector',head)
# Open-top shape for a coarse 20 x 34 x 26 mm packaging check.
export('xl330-envelope',box(20,34,26)-box(16,30,27).translate((0,0,2)))
