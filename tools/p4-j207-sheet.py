"""DC sheet sensitivity from filled KiCad copper. Resistances in milliohms.

The cell pitch is in mm. Only the connected mesh contributes. Disconnected
islands cannot reduce the result. Solder and package losses remain external.
"""
import math
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import sexpdata
import shapely as sh


def children(x, k):
    return [s for s in x if isinstance(s, list) and s and str(s[0]) == k]


def get(x, k):
    return children(x, k)[0][1:]


def solve(board, net, source, drain, pitch):
    layers = [l[1] for l in children(get(get(board,'setup'),'stackup'),'layer')
              if l[1].endswith('.Cu')]
    copper = {name: [] for name in layers}
    holes = []
    ports = [[], []]
    for z in children(board,'zone'):
        if get(z,'net')[0] == net:
            for fill in children(z,'filled_polygon'):
                poly = sh.Polygon([pt[1:] for pt in children(get(fill,'pts'),'xy')])
                copper[get(fill,'layer')[0]].append(poly.buffer(0))
    for s in children(board,'segment'):
        if get(s,'net')[0] == net:
            line = sh.LineString([get(s,'start'),get(s,'end')])
            copper[get(s,'layer')[0]].append(line.buffer(get(s,'width')[0]/2))
    for v in children(board,'via'):
        if get(v,'net')[0] == net:
            xy = sh.Point(*get(v,'at')[:2])
            holes.append((xy,get(v,'drill')[0]))
            for shapes in copper.values():
                shapes.append(xy.buffer(get(v,'size')[0]/2))
    for f in children(board,'footprint'):
        ref = next(t[2] for t in children(f,'property') if t[1]=='Reference')
        fx,fy,*angle = get(f,'at')
        theta = -math.radians(angle[0] if angle else 0)
        for p in children(f,'pad'):
            if not children(p,'net') or get(p,'net')[0]!=net or 'Cu' not in str(get(p,'layers')):
                continue
            dx,dy,*orient = get(p,'at')
            x=fx+dx*math.cos(theta)-dy*math.sin(theta)
            y=fy+dy*math.cos(theta)+dx*math.sin(theta)
            w,h=get(p,'size')
            if (orient or [0])[0]%180:
                w,h=h,w
            point=sh.Point(x,y)
            through='*.Cu' in get(p,'layers')
            if through:
                holes.append((point,get(p,'drill')[0]))
            shape=point.buffer(min(w,h)/2) if through else sh.box(x-w/2,y-h/2,x+w/2,y+h/2)
            for layer in layers if through else [get(f,'layer')[0]]:
                copper[layer].append(shape)
                for ix,terminals in enumerate([source,drain]):
                    if ref+'.'+p[1] in terminals and (not through or layer=='F.Cu'):
                        ports[ix].append((layer,shape.buffer(-min(.10,min(w,h)/5))))
    xx,yy=np.meshgrid(np.arange(-24,1,pitch),np.arange(27,48,pitch))
    holes=[(p,d) for p,d in holes if -23.9<p.x<.9 and 27.1<p.y<47.9]
    void=sh.union_all([p.buffer(d/2) for p,d in holes])
    grid=np.full((len(layers),*xx.shape),-1,dtype=np.int32)
    count=0
    for iz,l in enumerate(layers):
        shape=sh.union_all(copper[l]).difference(void)
        mask=sh.contains_xy(shape,xx,yy)
        grid[iz][mask]=np.arange(count,count+mask.sum())
        count+=int(mask.sum())
    edges=[]
    def connect(ai,bi,conductance):
        use=(ai>=0)&(bi>=0)
        edges.append((ai[use],bi[use],np.full(use.sum(),conductance)))
    # 60 um minimum thickness, 20% lateral loss, hot factor 1.25545.
    rho=.01724*1.25545
    g=.060*.80/rho
    connect(grid[:,1:,:],grid[:,:-1,:],g)
    connect(grid[:,:,1:],grid[:,:,:-1],g)
    for p,d in holes:
        # Divide the cylindrical barrel into parallel azimuthal sectors.
        wall=np.abs(np.hypot(xx-p.x,yy-p.y)-d/2-pitch/2)<pitch/2
        for iz in range(len(layers)-1):
            ai,bi=grid[iz][wall],grid[iz+1][wall]
            dz=([.25,1.03,.25] if len(layers)==4 else [1.53])[iz]
            connect(ai,bi,math.pi*d*.020/(rho*1.10*dz*max(1,wall.sum())))
    left,right,w=(np.concatenate(v) for v in zip(*edges))
    mat=sp.coo_matrix((w,(left,right)),shape=(count,count)).tocsr()
    mat=mat+mat.T
    ix=[]
    for entries in ports:
        cells=np.unique(np.concatenate([grid[layers.index(l)][sh.contains_xy(gm,xx,yy)] for l,gm in entries]))
        ix.append(cells[cells>=0])
    _,labels=sp.csgraph.connected_components(mat)
    if not all(len(k) for k in ix) or len(set(labels[np.concatenate(ix)]))!=1:
        raise ValueError(('power network disconnected',net,pitch))
    # Uniform injection at copper lands. Ground a single numerical datum.
    load=np.zeros(count)
    for k,sign in zip(ix,(1,-1)):
        load[k]=sign/len(k)
    live=labels==labels[ix[0][0]]
    live[ix[0][0]]=False
    lap=sp.csgraph.laplacian(mat).tocsr()[live][:,live]
    return float(load[live]@sp.linalg.spsolve(lap,load[live]))


def check_stack(board):
    stack=children(get(get(board,'setup'),'stackup'),'layer')
    values=[(l[1],get(l,'thickness')[0]) for l in stack
            if l[1].endswith('.Cu') or l[1].startswith('dielectric')]
    if values!=[('F.Cu',.07),('dielectric 1',.18),('In1.Cu',.07),('dielectric 2',.96),
                ('In2.Cu',.07),('dielectric 3',.18),('B.Cu',.07)]:
        raise ValueError(('CT155 stackup changed',values))
    vias={(get(v,'net')[0],*get(v,'at')[:2]) for v in children(board,'via')
          if get(v,'drill')==[.3] and get(v,'size')==[.65]}
    for net,pts in [('/SYS5',[(-10.75,43.45),(-10.15,42.8),(-11.35,42.8)]),
                    ('/RAW5',[(-18.7,33.9),(-15.3,33.7)]),('/SAFE5',[(-12.2,45.8),(-18.4,46.9)])]:
        if any((net,*pt) not in vias for pt in pts):
            raise ValueError(('CT155 stitching changed',net))
    fills={(get(z,'net')[0],get(f,'layer')[0]) for z in children(board,'zone')
           for f in children(z,'filled_polygon')}
    if not {('/RAW5','In1.Cu'),('/SYS5','In1.Cu'),('/VIN_RETURN','In2.Cu')}<=fills:
        raise ValueError('CT155 power planes missing or unfilled')


def extract(path,pitch,strict=True):
    board=sexpdata.loads(Path(path).read_text())
    if strict:
        check_stack(board)
    cases=[('/RAW5',{'U160.7','U160.8'},{'U161.5'}),
           ('/SYS5',{'U161.6'},{'J157.2'}),
           ('/VIN_RETURN',{'J157.6'},{'U160.15'})]
    return [solve(board,*case,pitch) for case in cases]


if __name__=='__main__':
    import sys
    for pitch in (.1,.075,.05):
        values=extract(sys.argv[1],pitch)
        print('pitch, RAW5/SYS5/return and sum mOhm',pitch,values,sum(values),flush=True)
