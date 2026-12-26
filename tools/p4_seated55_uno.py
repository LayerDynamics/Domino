"""Q0 loaded UNO-Q interface for the fixed P54 stack. Geometry study only.

The ABX00162 simplified model represents JMEDIA1/JMISC1 as filled cuboids.
Model the mated occupancy of the two 2x30 receptacles for the distributed
ASX00083 FTSH model. Retain unmodified inputs in Power54.FCStd.
The receiver wall profile describes the occupied envelope of housing and
loaded contact system together. It does not predict compliance or retention.
"""
import FreeCAD as App
import Part
V=App.Vector
ROWS=((3,123,11.42977613256,11.42740136254),(4,126,58.29050551578,58.29040032494))
PITCH=1.27
PIN=.4064                       # ASX00083 distributed STEP shaft square
FACE=225.                       # connector mating plane in the neutral pose
MID=8.67869687733               # nominal socket axis in P54
# Q0 design assumptions. Loaded blade lands flush with the shaft on both
# sides. Use the constant measured paired registration instead of adapting
# the receptacle to arbitrary pin movement. All dimensions in mm.
DY=-.00008000071
MOUTH=.635
DEPTH=3.50
BEARING=(1.10,1.60)

def need(ok,detail):
    if not ok:
        raise ValueError(detail)

def way(x,y):
    """Blind receiver void with symmetric taper into loaded bearing flats."""
    half=MOUTH/2
    profile=[(-.1,half),(BEARING[0]-.35,half),(BEARING[0],PIN/2),
             (BEARING[1],PIN/2),(BEARING[1]+.35,half),(DEPTH,half)]
    pts=[V(x-half,y+sign*w+(DY if w==PIN/2 else 0),FACE-depth)
         for sign,path in [(1,profile),(-1,reversed(profile))] for depth,w in path]
    return Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(MOUTH,0,0))

def fix(doc):
    u=doc.UNO
    src=u.Shape
    carrier=doc.ASX00083.Shape.Solids
    bits=src.Solids
    need(len(bits)==len(carrier)==128,'P54 solid inventory changed')
    original=u.Placement
    for i,j,x,px in ROWS:
        box,pins=bits[i],carrier[j]
        need((box.CenterOfMass-V(x,MID,222.5)).Length<1e-6 and
             len(box.Faces)==6 and abs(box.Volume-579.083239794)<1e-6,
             ('unexpected socket',i))
        need((pins.CenterOfMass-V(px,MID+DY,224.49712726)).Length<1e-6 and
             abs(pins.Volume-55.64746342842)<1e-6,('unexpected header',j))
        collision=box.common(pins)
        need(len(collision.Solids)==60 and abs(collision.Volume-29.04785496)<1e-5,
             'unexpected stock interface')
        # Independent analytic receiver array on the socket's own pitch grid.
        # No pin solid is used as a cutting tool.
        voids=[way(x+column*PITCH,MID+(row-14.5)*PITCH)
               for column in (-.5,.5) for row in range(30)]
        housing=Part.makeBox(box.BoundBox.XLength,box.BoundBox.YLength,5.,
                            V(box.BoundBox.XMin,box.BoundBox.YMin,220.))
        loaded=housing.cut(Part.makeCompound(voids))
        need(len(loaded.Solids)==1 and loaded.isValid(),('invalid loaded socket',i))
        need(all(abs(getattr(loaded.BoundBox,k)-getattr(box.BoundBox,k))<1e-6
                 for k in ('XMin','YMin','ZMin','XMax','YMax','ZMax')),
             ('socket exterior changed',i))
        bits[i]=loaded.Solids[0]
        print('UNO55',i,j,'stock',collision.Volume,'count',len(collision.Solids),
              'insertion',FACE-pins.BoundBox.ZMin,'void',box.Volume-loaded.Volume,flush=True)
    for solid in bits:
        solid.Placement=original.inverse().multiply(solid.Placement)
    replaced=Part.makeCompound(bits)
    replaced.Placement=original
    u.Shape=replaced
    u.Placement=original
    u.addProperty('App::PropertyString','MatingModel','Interface')
    u.MatingModel='Q0 loaded sockets. 2 x 60 contacts, 1.27 mm pitch. SM2554V6 cavity and loaded section unverified. Original 58.09571 mm3 in stock model.'
    doc.recompute()
    need((src.BoundBox.Center-u.Shape.BoundBox.Center).Length<1e-5, 'UNO envelope moved')
    need(u.Placement.isSame(original,1e-7),'UNO moved')
