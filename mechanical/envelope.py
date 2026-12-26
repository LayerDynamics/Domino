"""Side elevation study in mm. +x faces the user. Center pivot."""
from math import radians, sin, cos
from pathlib import Path

body_h, body_d = 96, 126
head_h, head_d = 94, 86
poses = [('Sleep', 0, 131, 0), ('Idle', 0, 160, 0),
         ('Attend', 18, 177, 15), ('Stretch', 0, 190, 0)]


def corners(x, z, deg):
    a = radians(deg)
    return [(x+i*head_d/2*cos(a)-j*head_h/2*sin(a),
             z+i*head_d/2*sin(a)+j*head_h/2*cos(a))
            for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]


def render():
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 340">',
           '<rect width="800" height="340" fill="#17272d"/>',
           '<g font-family="monospace" fill="#eae6d8" text-anchor="middle">',
           '<text x="400" y="24">DOMINO / SIDE STUDY 01  ·  mm  ·  front →</text>']
    for n,(name,x,z,a) in enumerate(poses):
        pts = corners(x,z,a)
        top = max(p[1] for p in pts)
        gap = min(p[1] for p in pts)-body_h
        print(name, round(top,2), round(gap,2))
        assert 170 <= top <= 250
        assert gap >= 0 or (name == "Sleep" and gap >= -14)
        b = body_d/2
        svg.extend([f'<g transform="translate({95+n*200} 280)">',
                    f'<path d="M{-b} 0 V-{body_h} H-46 v14 h92 v-14 H{b} V0Z" fill="#b3b9af"/>',
                    f'<path d="M0 -82 L{x} {-z}" stroke="#de8746" stroke-width="16"/>',
                    f'<g transform="translate({x} {-z}) rotate({-a})">',
                    f'<rect x="{-head_d/2}" y="{-head_h/2}" width="{head_d}" height="{head_h}" rx="10"/>',
                    f'<path d="M{head_d/2-4} -32 v64" stroke="#327564" stroke-width="7"/>',
                    '<circle r="4" fill="#de8746"/></g>',
                    f'<text y="23">{name} / {top:.0f}</text><text y="43" font-size="12">gap {gap:+.1f}</text></g>'])
    Path(__file__).with_suffix('.svg').write_text('\n'.join(svg+['</g></svg>']))


if __name__ == '__main__':
    render()
