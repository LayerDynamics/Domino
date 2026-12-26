"""Sagittal two-link feasibility, mm, degrees, N m. No actuator commands."""
from math import acos, atan2, cos, degrees, hypot, sin, dist
from envelope import poses, corners, body_h

BASE = (0, 60)
L = 68
MASS = .45


def sample(x, z, pitch):
    radius = hypot(x, z-BASE[1])
    a = atan2(z-BASE[1], x) + acos(radius/(2*L))
    elbow = (L*cos(a), BASE[1]+L*sin(a))
    assert abs(dist(elbow,(x,z))-L) < 1e-6
    b = atan2(z-elbow[1], x-elbow[0])
    head = corners(x,z,pitch)
    if min(v for _,v in head) < body_h:
        assert min(v for _,v in head) >= body_h-14
        assert max(abs(u) for u,_ in head) < 46
    return (*elbow, degrees(a), degrees(b-a), pitch-degrees(b),
            MASS*9.81*abs(x-elbow[0])/1000)


if __name__ == '__main__':
    path = [poses[i] for i in (0,1,2,3,1,0)]
    samples = [sample(*(u+(v-u)*i/100 for u,v in zip(start[1:], end[1:])))
               for start,end in zip(path,path[1:]) for i in range(101)]
    for name, values in zip(('elbow x','elbow z','base deg','elbow deg',
                             'wrist deg','elbow gravity Nm'), zip(*samples)):
        print(name, round(min(values),3), round(max(values),3))
    for offset in (10, 35, 55):
        print('Pitch', offset, 'mm', round(MASS*9.81*offset/1000,3),'Nm')
