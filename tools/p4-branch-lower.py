"""Three independent DC pairs. Logical J3 cavities require supplier mate verification."""
from pathlib import Path
import runpy,json
import FreeCAD as A,Part
V=A.Vector
here=Path(__file__).parent
def apply(d):
    lib=runpy.run_path(str(here/'p4-neck-feed.py'))
    def setwire(o,edges,p,direction):
        info={}
        o.Shape=lib['tube'](edges,p,direction,info)
        for n,k in [('RouteLength','length'),('MinimumBendRadius','min_radius')]:
            if not hasattr(o,n):o.addProperty('App::PropertyLength',n,'Harness')
            setattr(o,n,info[k])
        print(o.Name,info,flush=True)
    guards=[]
    plate=d.BasePlateCenter.Shape
    for i,leg in enumerate(('Return','Supply')):
        x=-35.5+2.54*i
        end=(-34.,-30.06)[i]
        pts=[V(x,-48.65,20.645),V(x,-54.45,20.645),V(end,-59.1,16),V(end,-59.1,10.2)]
        c=Part.BezierCurve()
        c.setPoles(pts)
        wire=d.getObject('MotorInput'+leg)
        setwire(wire,[c.toShape(),Part.makeLine(pts[-1],V(end,-59.1,-2))],pts[0],V(0,-1,0))
        wire.Label='FM dedicated motor '+leg.lower()+' to J702'
        def bore(r,z,h):return Part.makeCylinder(r,h,V(end,-59.1,z))
        plate=plate.cut(bore(1.82,4,9))
        guards.append(bore(1.8,5,5.2).fuse(bore(1.95,5,1)).cut(bore(1.37,4,8)))
    d.BasePlateCenter.Shape=plate
    d.addObject('Part::Feature','MotorDCGrommets').Shape=Part.makeCompound(guards)
    for name,row in json.loads((here/'p4-branch-paths.json').read_text()).items():
        p=[V(*v) for v in row]
        c=Part.BSplineCurve()
        n=len(p)
        c.buildFromPolesMultsKnots(p,[4]+[1]*(n-4)+[4],list(range(n-2)),False,3)
        o=d.addObject('Part::Feature','DC'+name)
        o.Label='Split harness • '+name
        setwire(o,[c.toShape(i,i+1) for i in range(n-3)],p[0],p[1]-p[0])
    d.recompute()
