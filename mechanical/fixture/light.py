"""Open-ended sensor fit coupons. Published 25.5 x 17.7 x 4.6 mm envelope."""
from pathlib import Path
import manifold3d as m
import trimesh

def box(x,y,z):
    return m.Manifold.cube((x,y,z),center=True).translate((0,0,z/2))

def export(name,solid):
    mesh=solid.to_mesh()
    part=trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts)
    part.apply_translation(-part.bounds[0])
    path=Path(__file__).with_name(name+'.stl')
    part.export(path)
    loaded=trimesh.load_mesh(path)
    assert loaded.is_volume and loaded.is_watertight
    print(name,loaded.extents)

if __name__ == "__main__":
    export('light-gauge',box(25.5,17.7,4.6))
    for clearance in (.25,.5):
        slot=17.7+2*clearance
        # Cable exits both ends. An open underside keeps pads off the center floor.
        body=box(30,slot+4,7)-box(32,slot,8).translate((0,0,2))
        body-=box(23,13,9)
        export('light-tray-'+str(int(clearance*100)),body)
