"""Compare mounted board sheets with independent KiCad XML exports."""
from collections import Counter
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

work = Path(sys.argv[1])
system = ET.parse(work / "system.xml")
source = Path(__file__).resolve().with_name("DominoP4.kicad_sch")
if Path(system.findtext("design/source")).resolve() != source:
    raise ValueError("Wrong system project")


def snapshot(tree, path):
    parts = {}
    for comp in tree.findall("components/comp"):
        if comp.find("sheetpath").get("names") != path:
            continue
        ref = comp.get("ref")
        if ref in parts:
            raise ValueError(("duplicate reference", ref))
        parts[ref] = (comp.findtext("value"), comp.findtext("footprint"))
    nets = Counter()
    for net in tree.findall("nets/net"):
        pins = sorted((n.get("ref"), n.get("pin"), n.get("pintype"))
                      for n in net.findall("node") if n.get("ref") in parts)
        if pins:
            nets[tuple(pins)] += 1
    if not parts or not nets:
        raise ValueError(("empty sheet", path))
    return parts, nets


# Sheet-local comparison alone cannot detect a net joining two board sheets.
# All inter-sheet connections in this design are detachable harness links.
owners = {c.get("ref"): c.find("sheetpath").get("names")
          for c in system.findall("components/comp")}
def isolated(net):
    return len({owners[node.get("ref")] for node in net.findall("node")}) == 1

nets = system.findall("nets/net")
for net in nets:
    if not isolated(net):
        raise ValueError(("unexpected cross-sheet net", net.get("name")))
    node = net.find("node")
    foreign = next(n.find("node") for n in nets
                   if owners[n.find("node").get("ref")] != owners[node.get("ref")])
    net.append(foreign)
    try:
        if isolated(net):
            raise ValueError(("missed cross-sheet short", net.get("name")))
    finally:
        net.remove(foreign)
print(f"cross_sheet_shorts_rejected={len(nets)}")
checked = 0
for board in ("Torso", "Head", "Power"):
    project = ET.parse(work / (board + ".xml"))
    sheet = f"/{board} distribution/"
    actual = snapshot(system, sheet)
    expected = snapshot(project, "/")
    if actual != expected:
        raise ValueError((board, "root and board disagree", actual, expected))
    nodes = [n for n in system.findall("nets/net/node") if n.get("ref") in actual[0]]
    for node in nodes:
        ref = node.get("ref")
        node.set("ref", "DISCONNECTED")
        try:
            if snapshot(system, sheet) == expected:
                raise ValueError(("missed disconnected contact", ref, node.get("pin")))
        finally:
            node.set("ref", ref)
        checked += 1
    if snapshot(system, sheet) != expected:
        raise ValueError(("restore failed", board))
    print(f"P4 PCB-SYS {board} parts={len(actual[0])} nets={sum(actual[1].values())} disconnected_detected={len(nodes)}")
print(f"boards_checked=3 disconnected_detected={checked} P4 PCB-SYS source={source}")

# The top level also contains external interfaces and logical aliases.
# Only standalone board exports establish which footprints get assembled.
import csv
rows = {}
for board in ("Torso", "Head", "Power"):
    parts, _ = snapshot(ET.parse(work / (board + ".xml")), "/")
    for ref, (value, footprint) in parts.items():
        if ref in rows or not footprint:
            raise ValueError(("duplicate or missing board footprint", ref))
        rows[ref] = ("HeadAKeyed" if board == "Head" else board, ref, value, footprint)
aliases = {"F1":"F503", "F2":"F502",
           "J14":"J503", "J15":"J505", "J16":"J504"}
values = {c.get("ref"):c.findtext("value") for c in system.findall("components/comp")}
# The three field inserts are real harness parts. F501 remains on Power.
for ref, role in {"F401":"FT 4A","F402":"FM 4A","F403":"FH 4A"}.items():
    if ref in rows or values.get(ref) != role:
        raise ValueError(("incorrect harness fuse",ref,role))
for ref, target in aliases.items():
    if ref in rows or target not in rows or values.get(ref) != "See "+target:
        raise ValueError(("unresolved diagram reference",ref,target))
if values.get("J416")!="NO JUMPER" or "J416" in rows or values.get("J411")!="J504 cable":
    raise ValueError("Obsolete power jumper or branch designation")
if {r for r in rows if r.startswith('F')} != {'F501','F502','F503'}:
    raise ValueError("Unexpected fuse population")
with (work / "board-population.csv").open("w",newline="") as output:
    writer = csv.writer(output)
    writer.writerow(("Board","Reference","Value","Footprint"))
    writer.writerows(rows.values())
print(f"PCB-SYS board_references={len(rows)} aliases_checked={len(aliases)} fuse_holders=3")

# Keep the published population tied to the actual three hierarchy members.
with source.with_name("board-population.csv").open(newline="") as f:
    published = list(csv.reader(f))
if published[0] != ["Board","Reference","Value","Footprint"] or Counter(map(tuple,published[1:])) != Counter(rows.values()):
    raise ValueError("Stale published board-population.csv")
