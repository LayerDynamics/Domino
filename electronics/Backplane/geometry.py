"""Measure routed Domino boards with the KiCad 10 Python interpreter.

Squares are trace length divided by width, summed over segments. They
describe copper geometry, not resistance through a branched network.
"""
import json
import heapq
import math
from pathlib import Path
import sys

import pcbnew as pcb


def xy(point):
    return round(pcb.ToMM(point.x), 4), round(pcb.ToMM(point.y), 4)


def path_geometry(board):
    """Shortest L/W path on one layer. Split tracks at collinear junctions."""
    pads = {f.GetReference() + '.' + a.GetNumber(): xy(a.GetPosition())
            for f in board.GetFootprints() for a in f.Pads()}
    if 'Q2.1' in pads and 'J9.2' in pads:
        pairs = [('MOTOR_IN', 'J9.2', 'Q2.1'), ('MOTOR_OUT', 'Q2.5', 'J10.2')]
    elif 'K1.1' in pads:
        pairs = [('MOTOR_IN', 'J9.2', 'K1.1'), ('MOTOR_OUT', 'K1.3', 'J10.2')]
    elif 'F1.1' in pads and 'Q1.1' in pads:
        pairs = [('BUS5', 'J6.2', 'F1.2'), ('BUS5', 'J6.2', 'F2.1'),
                 ('CTRL5_FUSED', 'F1.1', 'Q1.1'), ('CTRL5', 'Q1.5', 'J7.2'),
                 ('SYS5_FUSED', 'F2.2', 'Q2.1'), ('SYS5', 'Q2.5', 'J8.2')]
    elif 'F1.1' in pads:
        pairs = [('BUS5', 'J6.2', 'F1.2'), ('BUS5', 'J6.2', 'F2.1'),
                 ('CTRL5', 'F1.1', 'J7.2'), ('SYS5', 'F2.2', 'J8.2')]
    else:
        pairs = [('BUS5', 'J6.2', dest) for dest in ('J7.2', 'J8.2')]
    routes = {}
    for net, start, end in pairs:
        segments = [(xy(t.GetStart()), xy(t.GetEnd()), pcb.ToMM(t.GetWidth()))
                    for t in board.GetTracks() if not isinstance(t, pcb.PCB_VIA)
                    and t.GetNetname().lstrip('/') == net
                    and t.GetLayer() in (pcb.F_Cu, pcb.B_Cu)]
        nodes = {pads[start], pads[end]} | {p for a,b,w in segments for p in (a,b)}
        graph = {p: [] for p in nodes}
        for a,b,w in segments:
            points = sorted(p for p in nodes if
                            math.dist(a,p)+math.dist(p,b) <= math.dist(a,b)+1e-6)
            for x,y in zip(points, points[1:]):
                graph[x].append((y,w))
                graph[y].append((x,w))
        queue = [(0,0,math.inf,pads[start])]
        seen = set()
        while queue:
            squares,length,narrowest,x = heapq.heappop(queue)
            if x in seen:
                continue
            seen.add(x)
            if x == pads[end]:
                routes[start+'-'+end] = dict(mm=round(length,3),
                                              squares=round(squares,3), min_width=narrowest)
                break
            for y,w in graph[x]:
                d = math.dist(x,y)
                heapq.heappush(queue,(squares+d/w,length+d,min(narrowest,w),y))
        else:
            raise ValueError(f'No continuous copper trace from {start} to {end}')
    bypass = [round(math.dist(pads[f'U{i}.5'], pads[f'C{i}.2']),3)
              for i in (1,2,3) if f'U{i}.5' in pads and f'C{i}.2' in pads]
    return dict(power=routes, bypass_pad_spacing=bypass)


def measure(path):
    board = pcb.LoadBoard(str(path))
    # Measure milling centre lines, excluding the plotted Edge.Cuts stroke.
    edges = [d for d in board.GetDrawings() if d.GetLayer() == pcb.Edge_Cuts]
    points = [point for edge in edges for point in (edge.GetStart(), edge.GetEnd())]
    width, height = [pcb.ToMM(max(axis)-min(axis)) for axis in
                     ([p.x for p in points], [p.y for p in points])]
    vias = 0
    nets = {}
    for track in board.GetTracks():
        if isinstance(track, pcb.PCB_VIA):
            vias += 1
            continue
        name = track.GetNetname().lstrip('/')
        mm = pcb.ToMM(track.GetLength())
        w = pcb.ToMM(track.GetWidth())
        net = nets.setdefault(name, dict(mm=0, squares=0, min_width=w, max_width=w,
                                         wide_mm=0, wide_squares=0))
        if w >= 1:
            net['wide_mm'] += mm
            net['wide_squares'] += mm / w
        net['mm'] += mm
        net['squares'] += mm / w
        net['min_width'] = min(w, net['min_width'])
        net['max_width'] = max(w, net['max_width'])
    zones = [(board.GetLayerName(z.GetLayer()), z.GetNetname(), z.IsFilled())
             for z in board.Zones()]
    return dict(board=path.stem, width=width, height=height, area=width*height,
                **path_geometry(board),
                footprints=len(board.GetFootprints()), vias=vias, zones=zones,
                total_mm=sum(net['mm'] for net in nets.values()),
                nets={n: {k: round(v, 3) for k, v in net.items()}
                      for n, net in sorted(nets.items())})


if __name__ == '__main__':
    base = Path(__file__).resolve().parents[1]
    paths = list(map(Path, sys.argv[1:])) or [
        base / name / (name + '.kicad_pcb') for name in ('Backplane', 'RoboticsCarrier')]
    print(json.dumps([measure(p) for p in paths], indent=2))
