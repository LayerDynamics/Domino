"""Installed CT155, factory extension, shared return and JSPI registration checks."""
import math
import FreeCAD as App
import Part


def verify(parts, check_pair):
    for retired in ('CurrentBond','CurrentMount','CurrentBoltL','CurrentBoltR','CurrentPin7','CurrentPin8'):
        if retired in parts:
            raise ValueError('Obsolete JANALOG feed or bonded support: ' + retired)
    for a,b in [('ADCPlug','Board'), ('Splice','Ground'), ('Ground','ADCPlug'),
                ('CTPlug','Board'), ('BootJ156','CTPlug'), ('BootJ207','VINPlug'),
                ('ClipL','ClipBondL'), ('ClipR','ClipBondR'), ('ClipBondL','Guide'),
                ('ClipBondR','Guide'), ('Screw','Guide')]:
        check_pair('Current'+a,'Current'+b,True)
    for wire in ('VIN','Return'):
        for mate in ('CTPlug','VINPlug','BootJ156','BootJ207'):
            check_pair('Current'+wire,'Current'+mate,True)
        check_pair('Current'+wire,'CurrentBoard',False)
    check_pair('CurrentVIN','CurrentReturn',False)
    check_pair('CurrentSplice','SenseLead0',True)
    check_pair('CurrentVINPlug','HeadBoard',True)
    for pin,wire in [(4,'Supply'),(11,'Signal'),(12,'Reference')]:
        tip='CurrentPin'+str(pin)
        check_pair(tip,'UNO',True)
        check_pair(tip,'Current'+wire,True)
        check_pair('Current'+wire,'CurrentADCPlug',True)
    board=parts['CurrentBoard']
    if len(board.Solids)!=84 or not board.isValid():
        raise ValueError('Expected populated JSPI CT155')
    # Independent landmarks for the supervisory IC, correction amplifier,
    # reference, and eFuse timer. All are on the component side of CT155.
    for name,x,y,volume in [('U168',-2.9,36.5,6.48),('C181',.65,35.45,.93),
                            ('R183',.15,39.25,.537),('R184',-3.25,39.25,.537),('U167',-15.65,45.95,6.48),('C178',-12.1,46.8,.93),('C179',-12.1,44.9,.93),('C180',-24,39.05,.93),('U162',-24,41.7,6.48),('U163',-23,26.35,6.48),
                            ('U164',-18.9,23.1,3.982),('C167',-8.7,32.15,.93),
                            ('C173',-15.05,22.45,.93),('C174',-15.05,24.4,.93),('C165',-6.55,39.2,.93),('R179',-7.,42.,.537)]:
        found=[s for s in board.Solids if abs(s.CenterOfMass.x-(5.66944+x))<.05
               and abs(s.CenterOfMass.y-(y-33.4573))<.05
               and 195.3<s.CenterOfMass.z<196.3 and abs(s.Volume-volume)<.02]
        if len(found)!=1:
            raise ValueError(('Missing or misplaced JSPI protection',name))
    # RAW5 reservoir upstream of the series eFuse, 1210 bodies.
    for ref,x,y in [('C171',-15.325,36),('C172',-14.75,30.75)]:
        found=[s for s in board.Solids if abs(s.CenterOfMass.x-(5.66944+x))<.05
               and abs(s.CenterOfMass.y-(y-33.4573))<.05
               and abs(s.CenterOfMass.z-(197.925-2.83))<.05 and abs(s.Volume-19.051)<.02]
        if len(found)!=1:
            raise ValueError(('Missing or misplaced RAW5 reservoir',ref))
    # The independent trip latch and decoupling are on the reverse side.
    for name,x,y,z,volume in [('Q169',-6.72,42.8,.75,4.403),('Q170',-2.6,36.3,.75,4.403),
                               ('R181',-6.6,45.75,.415,2.596),('R182',.72,36.5,.359,.537),('Q168',-25.5,45.55,.75,4.403),('R180',-25.9,37.15,.359,.537),('Q165',-8.3,26.45,.75,4.403),('Q166',-11.15,31.8,.75,4.403),
                               ('U165',-20.,44.6,.622,3.982),('C175',-15.75,45.5,.52,.93),('C176',-15.75,42.75,.52,.93),('Q167',-10.45,36.95,.75,4.403),('C168',-26.7,39.25,.52,.93),
                               ('U169',-8.7,-1.3,.622,3.982),('C182',-4.9,-.3,.52,.93),('C183',-4.9,-2.25,.52,.93),
                               ('Q171',-8.5,10.75,.637,30.683),('Q172',-7.025,17.325,.75,4.403),
                               ('R185',-6.9,19.85,.359,.537),('R186',-6.65,14.8,.359,.537),('R175',-7.,21.4,.359,.537),('R176',-6.95,35.85,.359,.537),
                               ('U166',-11.25,40.4,.906,6.566),('C177',-7.5,39.1,.52,.93),('R177',-6.95,32.8,.359,.537),('R178',-26.65,41.85,.359,.537)]:
        found=[s for s in board.Solids if abs(s.CenterOfMass.x-(5.66944+x))<.05
               and abs(s.CenterOfMass.y-(y-33.4573))<.05
               and abs(s.CenterOfMass.z-(197.925+z))<.05 and abs(s.Volume-volume)<.02]
        if len(found)!=1:
            raise ValueError(('Missing or misplaced independent cutoff',name))
    # Single turn of 1 mm diameter W155 in the 8 mm Hall aperture.
    # The 16 AWG stock cable must remain entirely outside the sensor.
    gauge=Part.makeCylinder(3.95,.1,App.Vector(24.25744,-30.5073,184.995),App.Vector(0,1,0))
    crossings=[abs(s.common(gauge).Volume) for s in board.Solids if s.BoundBox.intersect(gauge.BoundBox)]
    if sum(v>1e-6 for v in crossings)!=1 or abs(sum(crossings)-.025*math.pi)>1e-5:
        raise ValueError(('W155 primary gauge mm3',crossings))
    for lead in ('CurrentVIN','CurrentReturn'):
        if abs(gauge.common(parts[lead]).Volume)>1e-6:
            raise ValueError('Factory lead in Hall aperture: '+lead)
    # Check six pins inside the modeled contact mouths. Commercial spring
    # deflection and contact force require separate supplier/bench evidence.
    for pin in range(6):
        x=6.30844-2.54*(pin%2)
        y=12.4937-2.54*(pin//2)
        axis=App.Vector(x,y,212)
        pin_probe=Part.makeCylinder(.2,3,axis)
        sleeve=Part.makeCylinder(.91,3,axis).cut(Part.makeCylinder(.83,3,axis))
        if abs(parts['UNO'].common(pin_probe).Volume-pin_probe.Volume)>1e-5:
            raise ValueError(('Missing JSPI pin',pin+1))
        if abs(board.common(sleeve).Volume-sleeve.Volume)>1e-5 or board.common(pin_probe).Volume>1e-6:
            raise ValueError(('Unseated J157',pin+1))
    check_pair('CurrentBoard','UNO',False)
    for name in ('CurrentClipL','CurrentClipR'):
        lip=parts[name].copy()
        lip.translate(App.Vector(0,0,-.2))
        if lip.common(parts['UNO']).Volume<.05:
            raise ValueError('No positive capture at '+name)
    # Test the guide alone, before JSPI pins first engage at 4.225 mm.
    # H1552's keyed post must intercept either axis at +/- one connector pitch.
    for dx,dy in [(0,0),(2.54,0),(-2.54,0),(0,2.54),(0,-2.54)]:
        moving=board.copy()
        moving.translate(App.Vector(dx,dy,-4.4))
        volume=moving.common(parts['CurrentGuide']).Volume
        print('J157 index test',dx,dy,volume,'mm3',flush=True)
        if (dx or dy) and volume<.1 or not (dx or dy) and volume>1e-6:
            raise ValueError(('J157 registration',dx,dy,volume))
    moved=board.copy()
    moved.translate(App.Vector(0,0,-.5))
    if moved.common(parts['CurrentScrew']).Volume<.1:
        raise ValueError('No transverse retention')
    print('CT155 fixed primary and stock extension seats, six JSPI axes and mechanical stops verified',flush=True)
