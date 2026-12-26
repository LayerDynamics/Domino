"""Side-view screening model. Dimensions in mm. Positive x faces forward."""
from math import acos, atan2, cos, sin, hypot, radians
from envelope import poses

def sweep(base, length, height):
    rows = []
    path = [poses[i] for i in (0,1,2,3,1,0)]
    for start,end in zip(path,path[1:]):
        for i in range(101):
            x,z,p = (a+(b-a)*i/100 for a,b in zip(start[1:],end[1:]))
            z += (height-94)/2
            dx,dz = x-base[0],z-base[1]
            reach = hypot(dx,dz)
            angle = atan2(dz,dx)+acos(reach/(2*length))
            ex,ez = base[0]+length*cos(angle),base[1]+length*sin(angle)
            half = 43*abs(sin(radians(p)))+height/2*cos(radians(p))
            # Distance from elbow center to nearer solid rim in side view.
            gap = hypot(max(0,46-abs(ex)),max(0,ez-96))
            rows.append((gap-8,2*length-reach,z+half,.45*9.81*abs(x-ex)/1000,ex,ez))
    return rows

if __name__ == '__main__':
    for base,length,height in [((0,60),68,94),((32,64),68,102),((34,68),68,102)]:
        rows=sweep(base,length,height)
        print(base, 'min rim clearance, reach reserve, max height, max gravity torque',
              [round(f(col),3) for f,col in zip((min,min,max,max),zip(*rows))])

def drawing():
    from pathlib import Path
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 340">',
         '<rect width="800" height="340" fill="#17272d"/>',
         '<g font-family="monospace" fill="#eae6d8" text-anchor="middle">',
         '<text x="400" y="24">DOMINO 03 / NECK STUDY · mm · front →</text>']
    rows=sweep((34,68),68,102)
    for n,(name,x,z,p) in enumerate(poses):
        _,_,top,_,ex,ez=rows[101*n]
        svg.extend([f'<g transform="translate({95+200*n} 280)">',
                    '<path d="M-63 0V-96H-46V-82H46V-96H63V0Z" fill="#435455"/>',
                    '<path d="M-46 -96H46" stroke="#cfd6c4" stroke-dasharray="3 3"/>',
                    f'<g transform="translate({x} {-z-4}) rotate({-p})">',
                    '<rect x="-43" y="-51" width="86" height="102" rx="11" fill-opacity=".75"/>',
                    '<path d="M38 -44.74v89.48" stroke="#72fed3" stroke-width="5"/></g>',
                    f'<path d="M34 -68L{ex} {-ez}L{x} {-z-4}" stroke="#ffab72" stroke-width="5" fill="none"/>',
                    f'<circle cx="{ex}" cy="{-ez}" r="8" fill="#ffab72"/>',
                    '<circle cx="34" cy="-68" r="4"/>',
                    f'<circle cx="{x}" cy="{-z-4}" r="4"/>',
                    f'<text y="28">{name} · {top:.0f}</text></g>'])
    Path(__file__).with_suffix('.svg').write_text('\n'.join(svg+['</g></svg>']))

if __name__ == '__main__':
    drawing()
