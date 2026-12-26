"""J1, Amphenol SFW15R-1STE1LF, drawing 10172241 and GS-20-129.
Q1 seated kinematic study. Unloaded geometry is the C3168538 proxy embedded
in the input, with each spring fused to the plastic body. Neither the loaded
profile, preload nor actual spring travel has been qualified by Amphenol.
"""
import FreeCAD as App
import Part
import math

V=App.Vector
SOURCE='9b4be06b50e70085899fa39d60934c8f3efc6262de0780635a9c0d57bc06444a'

def require(ok,msg):
    if not ok: raise ValueError(msg)

def envelope(x,y0,z0,y1,z1,y2,z2):
    # Root span is kept identical. No flex or trim solid enters the construction.
    p=[V(x-.125,y,z) for y,z in [(-55.2,187.9),(y0,187.9),(y0,z0),(y1,z1),(y2,z2),
                                  (y2,189.85),(-55.2,189.85)]]
    return Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(.25,0,0))

def profiles(body,stroke):
    # Identify both complete sloped flanks at a centre tine in the STEP.
    coords=[v.Point for v in body.Vertexes if abs(v.Point.x-79.875)<1e-6]
    def vertex(y,z):
        hits=[v for v in coords if abs(v.y-y)<1e-6 and abs(v.z-z)<1e-5]
        require(len(hits)==1,('contact vertex',y,z))
        return hits[0].y,hits[0].z
    a,p=vertex(-55.11,188.388)
    b,q=vertex(-54.2,189.088)
    c,r=vertex(-54.71,189.645459)
    # Folding a two-link contact with axially sliding ends. Determine new
    # axial projections from fixed flank lengths. Solve the remaining axial
    # DOF from equality of the free and seated cross-sectional areas.
    d=b-stroke
    u=math.sqrt((b-a)**2+(q-p)**2-(d-a)**2)
    v=math.sqrt((b-c)**2+(r-q)**2-(d-c)**2)
    wipe=(stroke*(r-p)-(d-a)*(u-(q-p))-(d-c)*(v-(r-q)))/(2*(c-a))
    t=q-wipe
    require(188.738<t<190.538 and 187.9<t-u<t+v<189.85,'unsupported apex')
    return (a,p,b,q,c,r),(a,t-u,d,t,c,t+v)

def verify(doc):
    body=doc.J1SFW.Shape
    for name in ['J1Pads','J1Tail','J1Support']:
        target=doc.getObject(name).Shape
        vol=sum(abs(s.Volume) for s in body.common(target).Solids)
        print('J1 loaded',name,'mm3',vol,flush=True)
        require(vol<1e-8,('seated collision',name,vol))
    pads=doc.J1Pads.Shape.Solids
    require(len(pads)==15,'15 lanes required')
    for pad in pads:
        x=pad.CenterOfMass.x
        apex=Part.makeLine(V(x-.125,-54.409,doc.J1SFW.ApexZ),V(x+.125,-54.409,doc.J1SFW.ApexZ))
        require(abs(apex.common(body).Length-.25)<1e-6 and abs(apex.common(pad).Length-.25)<1e-6,('contact missing',x))
    require(body.isValid() and len(body.Solids)==4,'body integrity')
    require(abs(body.Volume-doc.J1SFW.FreeVolume)<1e-6,'material changed')
    for i,s in enumerate(body.Solids):
        for t in body.Solids[:i]:
            require(sum(abs(q.Volume) for q in s.common(t).Solids)<1e-7,'internal clash')
    print('J1 15 seated contacts, 0.25 mm each, material delta',body.Volume-doc.J1SFW.FreeVolume,flush=True)

def fix(doc):
    j=doc.J1SFW
    require(j.SourceSHA256==SOURCE and 'ApexZ' not in j.PropertiesList,'expected unloaded SFW15R')
    free=j.Shape
    solids=free.Solids
    body=max(solids,key=lambda s:s.Volume)
    # Application to this installed 0.309 mm cable only. Fixed pressure
    # plate is at Y=-54.100, unloaded contact crest at Y=-54.200.
    b=doc.J1Support.Shape.optimalBoundingBox(False)
    y=doc.J1Pads.Shape.optimalBoundingBox(False).YMin
    require(abs(b.YMax+54.1)<1e-6 and abs(b.YMax-y-.309)<1e-6,'wrong backing datum')
    stroke=.309-.100
    before,after=profiles(body,stroke)
    old=[envelope(x,*before) for x in range(73,88)]
    new=[envelope(x,*after) for x in range(73,88)]
    volume=sum(s.Volume for s in old)
    require(abs(volume-sum(s.Volume for s in new))<1e-7,'section loss')
    require(abs(Part.makeCompound(old).common(body).Volume-volume)<1e-6,'wrong contact profile')
    print('J1 stroke',stroke,'before',before,'seated',after,'material',volume,flush=True)
    seated=body.cut(tuple(old)).fuse(tuple(new)).removeSplitter()
    require(len(seated.Solids)==1 and seated.isValid(),'disconnected contact or invalid body')
    j.Shape=Part.makeCompound([seated.Solids[0] if s.isSame(body) else s for s in solids])
    j.addProperty('App::PropertyFloat','FreeVolume','Seat').FreeVolume=free.Volume
    j.addProperty('App::PropertyFloat','ApexZ','Seat').ApexZ=after[3]
    j.addProperty('App::PropertyFloat','TravelRequired','Seat').TravelRequired=stroke
    j.SeatNote='Q1 seated kinematic study. 0.309 mm backed CSI, 0.209 mm required travel. Verify real flex, loaded profile, wipe, pressure and latch.'
    doc.recompute()
    verify(doc)
