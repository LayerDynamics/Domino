"""Uncut 22-way FFC. Dimensions are nominal mm on the material midplane.
A straight edge stays straight in the flat regions. An oblique fold
wraps the stock onto a cylinder, so each longitudinal fibre follows
a helix. Its length includes axial travel, not just the arc length.
The loft samples the exact cylinder at 24 intervals per bend.
Radii and stiffener lengths are design assumptions pending sample checks.
"""
import FreeCAD as A,Part
from math import pi,sin,cos,sqrt
V=A.Vector
X,Y,Z=V(1,0,0),V(0,1,0),V(0,0,1)
def rect(pos,h,n):
    a=[pos-h-n,pos+h-n,pos+h+n,pos-h+n]
    return Part.makePolygon(a+[a[0]])
def make(y=45.,drop=32.,quarter=24.8,r1=3.6,verbose=False,withdraw=0.,reserve=0.):
    """Solve a movable U loop behind the display without stretching stock.

    withdraw is the panel-end disconnection stroke. reserve removes length
    analytically to check slack at fixed ends, never in the installed part.
    """
    assert 0 <= withdraw <= 4 and 0 <= reserve <= 4
    u=(235.1-230.2155)/2
    last=(44.95-drop-2*r1)/2
    # The diagonal half-turn's helical length cancels its two equal
    # projections. A change in available length moves the U by half that.
    base=(2*y-30.8437+pi*u+drop+235.1-190+52.2845-29
          +(pi/2-2)*quarter+pi*r1)
    depth=(200-reserve+withdraw-base)/2
    assert min(u,last,r1,quarter)>=2.44
    if verbose: print('loop depth',depth,'last radius',last,flush=True)
    q=V(52.2845,30.8437,230.2155)
    d=Y
    normal=-Z
    H=X*5.75
    solids=[]
    lengths=[]
    def line(l,end,thick=.2):
        nonlocal q,H
        if verbose: print('line',q,l,flush=True)
        assert l>abs((H-end).dot(d)),(l,H,end)
        # The oblique section spans more than 11.5 mm but its normal
        # projection is the full stock width everywhere.
        assert abs(H.cross(d).Length-5.75)<1e-7
        assert abs(end.cross(d).Length-5.75)<1e-7
        assert H.cross(d).dot(end.cross(d))>0
        a=[q-H,q+H,q+d*l+end,q+d*l-end]
        w=Part.makePolygon(a+[a[0]])
        s=Part.Face(w).extrude(normal*thick)
        s.translate(-normal*(thick/2))
        solids.append(s)
        lengths.append(l)
        q=q+d*l
        H=end
    def roll(axis,b,r,angle=pi):
        nonlocal q,d,normal,H
        a=V(axis);a.normalize()
        pitch=d.dot(a)
        speed=sqrt(1-pitch*pitch)
        tangent=(d-a*pitch)/speed
        sheets=[]
        L=angle*r/speed
        if verbose: print('roll',q,L,r,flush=True)
        for i in range(25):
            t=angle*i/24
            point=q+a*(pitch*r*t/speed)+tangent*(r*sin(t))+b*(r*(1-cos(t)))
            radial=b*cos(t)-tangent*sin(t)
            sheets.append(rect(point,H,radial*.1))
        solids.append(Part.makeLoft(sheets,True,False))
        lengths.append(L)
        normal=radial*normal.dot(b)
        d=a*pitch+(tangent*cos(angle)+b*sin(angle))*speed
        q=point
    line(5.5,X*5.75,.30)
    line(y-q.y,X*5.75)
    roll(X,Z,u)
    line(q.y+drop-quarter,X*5.75)
    roll(X,-Z,quarter,pi/2)
    line(q.z-190+depth,X*5.75)
    roll(X,-Y,r1)
    line(depth-pi*last/sqrt(2),(X-Z)*5.75)
    roll(X-Z,-Y,last)
    line(q.x-34.5-withdraw,-Z*5.75)
    line(5.5,-Z*5.75,.30)
    print('end',q,'material normal',normal,'total',sum(lengths),'lengths',lengths,flush=True)
    assert (q-V(29+withdraw,-44.95,190)).Length<1e-6 and (normal+Y).Length<1e-6 and abs(sum(lengths)+reserve-200)<1e-6
    assert all(s.isValid() for s in solids)
    return solids,lengths

def install(d):
    solids,lengths=make()
    ribbon=solids[0].fuse(solids[1:]).removeSplitter()
    # Two reinforced 5.5 mm tips at 0.30 mm, balance at 0.20 mm.
    assert ribbon.isValid() and len(ribbon.Solids)==1
    assert abs(ribbon.Volume-11.5*(200*.2+11*.1))<.001
    obj=d.addObject("Part::Feature","DSIRibbon")
    obj.Label="DSI | 22 pin 200 mm FFC | opposite contacts | nominal bends"
    obj.Shape=ribbon
    obj.addProperty("App::PropertyFloatList","DevelopedSegments","FFC").DevelopedSegments=lengths
    obj.addProperty("App::PropertyLength","StockLength","FFC").StockLength=sum(lengths)
    obj.addProperty("App::PropertyString","Connection","FFC").Connection="Carrier -Z to display +Y. Disconnect before cassette extraction."
    obj.addProperty("App::PropertyLength","GeometricReserve","FFC").GeometricReserve=4.
    obj.addProperty("App::PropertyLength","MinimumInsideRadius","FFC").MinimumInsideRadius=(235.1-230.2155)/2-.1
    d.HeadPackaging.addObject(obj)
