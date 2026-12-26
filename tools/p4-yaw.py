def yaw_lead(dy,dz,info=None):
    import FreeCAD as A, Part, math
    V=A.Vector
    Z=V(0,0,1)
    def curve(*pts):
        b=Part.BezierCurve()
        b.setPoles(list(pts))
        return b.toShape()
    start=V(64.5,38,25.58)
    p=V(43,54,64)
    anchor=V(25,21,115)
    tip=anchor+V(0,dy,dz)
    def rise(t,a):
        q=V(43,27,t)
        h=(a.z-t)*.4
        return curve(q,q+Z*h,a-Z*h,a)
    t=59
    length=rise(t,anchor).Length-t
    for i in range(14):
        t+=(rise(t,tip).Length-t-length)/2
    assert abs(rise(t,tip).Length-t-length)<.001
    q=V(43,54,t)
    end=V(9.9,-9+dy,123.2+dz)
    path=Part.Wire([curve(start,start+Z*13,V(55,54,36),V(55,54,51),V(55,54,64)),
                    Part.Arc(V(55,54,64),V(49,54,70),p).toShape(),
                    Part.makeLine(p,q),
                    Part.Arc(q,V(43,40.5,t-13.5),V(43,27,t)).toShape(),
                    rise(t,tip),
                    curve(tip,tip+Z*10,V(25,-1+dy,end.z),V(25,-9+dy,end.z),end+V(8,0,0)),Part.makeLine(end+V(8,0,0),end)])
    s=path.makePipeShell([Part.Wire([Part.makeCircle(1.25,start,Z)])],True,False)
    assert s.isValid() and len(s.Solids)==1
    if info is not None:
        info.update(length=path.Length,radius=1.25,spine=path,anchor=start)
    return s

def yaw_access(carrier,y=0,z=100):
    """Access through the right wrist wall for XL330 port, including 1 mm per side."""
    import FreeCAD as A, Part
    window=Part.makeBox(6,12,11.2,A.Vector(9,y-15,z+17.6))
    window=window.makeFillet(1.5,[e for e in window.Edges if e.BoundBox.XLength>5.9])
    opened=carrier.cut(window)
    assert opened.isValid() and len(opened.Solids)==1
    assert abs(carrier.Volume-opened.Volume-4*(12*11.2-(4-3.141592653589793)*1.5**2))<.001
    return opened
