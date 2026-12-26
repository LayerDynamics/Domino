"""Check saved P4 and carrier KiCad XML against the RC03 harness variant."""
import csv
import itertools
import sys
import runpy
import xml.etree.ElementTree as ET
from pathlib import Path

base = Path(__file__).resolve().parent
work = Path(sys.argv[1])


def wires(path):
    with path.open() as stream:
        return [(a, b) for a, b, *_ in list(csv.reader(stream))[1:]]


def groups(board, prefix="", include=None):
    xml = ET.parse(work / (board + ".xml"))
    result = []
    for net in xml.findall("nets/net"):
        pins = [prefix + node.attrib["ref"] + "." + node.attrib["pin"]
                for node in net.findall("node") if include is None or node.attrib["ref"] in include]
        if pins:
            result.append(pins)
    return result


# Use the manufactured boards for copper. Extract only isolated drive cable
# ends from the older system diagram, never its parallel power or U2D2 path.
nets = (groups("Power") + groups("Torso") + groups("Head") +
        groups("RoboticsCarrier", "RC.") + groups("CutLoop", "CUT.") + groups("Motor51") + groups("Startup51") +
        groups("system", include={"J411", "J412", "J13", "J414", "J415"}))
pins = {p for net in nets for p in net}
retained = [(a, b) for a, b in wires(base / "harness.csv") if a.startswith(("J415.", "J504.", "J505."))]
retained += [(a, b) for a, b in wires(base.parent / "mates.csv") if a.startswith("J205.")]
# Reuse the protected-rail pin checks for the active revision. Keep the
# head input/output branch outside the torso graph, but verify its pin map.
links = runpy.run_path(str(base.parents[2] / "tools/p4_power52_links.py"))
links["verify"](work / "Motor51.xml", work / "Startup51.xml", protected=True)
power = [edge for edge in links["read_links"]()
         if not any(pin.startswith(("J801.", "J802.")) for pin in edge)]
feed = base / "HeadFeed"
checker = runpy.run_path(str(feed / "check_feed.py"))
with (feed / "harness.csv").open() as stream:
    checker["check"](list(csv.DictReader(stream)))
source_edges = checker["source"]()
feed_edges = wires(feed / "harness.csv")
for edge in feed_edges:
    if edge[1].startswith(("J702.", "J801.")) and edge not in links["read_links"]():
        raise ValueError(("source and board maps disagree", edge))
# Common source and return exist only upstream of Split. Each branch
# carries its own full return to this point. All three fuses vary independently.
nets.extend([["Split.POS","Split.POS_T","Split.POS_H","Split.POS_M"], ["Split.RET","Split.RET_T","Split.RET_H","Split.RET_M"]])
pins.update(pin for edge in source_edges for pin in edge)
power.extend(source_edges)
pins.update("Split.POS_T Split.POS_H Split.POS_M Split.RET_T Split.RET_H Split.RET_M FT.in FT.out FM.in FM.out FH.in FH.out".split())
power += [edge for edge in feed_edges if edge not in power]
leads = wires(base / "rc03.csv") + power
# J8.1 and J105.1 are grounded on their own PCBs. Both cable cavities
# must be empty. Only the full-current pair may provide the TTL reference.
expected = set(zip("J412.1 J412.2 CUT.J602.1 CUT.J602.2 RC.J8.2 RC.J7.1 CUT.J603.2".split(),
                   "CUT.J601.1 CUT.J601.2 RC.J9.1 RC.J9.2 J105.2 CUT.J603.1 RC.J7.2".split())) | set(power)


main_return = ("J703.1", "J101.1")
input_return = ("Split.RET_M", "J702.1")
thin_return = ("RC.J8.1", "J105.1")


def referenced(schedule, extra=None):
    # Test copper continuity independently of the schedule allowlist. A bypass
    # is invisible to an ordinary net comparison until the main path is open.
    reached = {"RC.J8.1"}
    paths = nets + retained + schedule + ([extra] if extra else [])
    while True:
        count = len(reached)
        for path in paths:
            if not reached.isdisjoint(path):
                reached.update(path)
        if len(reached) == count:
            return "J105.1" in reached


def check(schedule, bridge=None):
    for cut in (input_return, main_return, ("Split.RET_T", "J501.2")):
        if referenced([edge for edge in schedule if edge != cut], bridge):
            raise ValueError(("parallel torso return", cut))
    if not referenced(schedule, bridge):
        raise ValueError("missing full-current reference")
    if len(schedule) != len(expected) or set(schedule) != expected:
        raise ValueError("RC03 conductor missing, reversed or duplicated")
    missing = {p for edge in retained + schedule for p in edge} - pins
    if missing:
        raise ValueError(missing)
    states = shorts = 0
    # K701 contact state is independent of its coil. A weld can pass 12 V
    # with the command absent. Never model the buck as a copper short.
    for drive, audio, cutoff, relay, contact, fuse, ft, fm, fh in itertools.product((False, True), repeat=9):
        component = {p: {p} for p in pins}

        def link(a, b):
            merged = component[a] | component[b]
            for pin in merged:
                component[pin] = merged

        for net in nets:
            for pin in net[1:]:
                link(net[0], pin)
        for a, b in retained + schedule:
            link(a, b)
        if bridge:
            link(*bridge)
        for closed, a, b in [(drive, "F502.1", "F502.2"), (audio, "F503.1", "F503.2"),
                             (cutoff, "CUT.K601.11", "CUT.K601.14"), (relay, "RC.K1.11", "RC.K1.14"),
                             (contact, "K701.11", "K701.14"), (fuse, "F501.1", "F501.2"),
                             (ft, "FT.in", "FT.out"), (fm, "FM.in", "FM.out"),
                             (fh, "FH.in", "FH.out"), (True, "R101.1", "R101.2")]:
            if closed:
                link(a, b)
        supply = component["J503.1"]
        command = drive and cutoff and relay
        raw = component["PSU.DC.3"]
        if "Split.POS_T" not in raw or "J702.1" not in component["PSU.DC.2"]:
            raise ValueError("Missing UHP split trunk")
        for pin, terminal in source_edges:
            if pin.startswith("AC1.") and component[pin] != {pin, terminal}:
                raise ValueError(("AC miswire or inadvertent earth bridge", pin))
        if (("J501.1" in raw) != ft or ("J502.1" in raw) != (ft and fuse)
                or ("J801.2" in raw) != fh):
            raise ValueError("torso or head protection bypass")
        if ("J702.2" in raw) != fm or ("R715.1" in raw) != (fm and contact):
            raise ValueError("motor input fuse or K701 contact bypass")
        if ("K701.A1" in supply) != command:
            raise ValueError("K701 command mismatch")
        for group in ("RC.K1.14 RC.J10.2 RC.R9.1 J701.2 K701.A1",
                      "RC.R9.2 RC.R10.1 RC.U4.6", "K701.A2 J701.1 RC.J10.1 J503.2",
                      "J502.1 J803.2 U802.5", "J702.2 K701.11", "K701.14 R715.1 U702.5",
                      "U804.6 J804.2 J414.1", "J415.1 J503.1",
                      "J502.2 J803.1 J804.1 J414.2 J415.2 J503.2 J702.1 J703.1 J101.1",
                      "L701.2 J703.2 J101.2", "RC.J8.2 J105.2 R101.1"):
            source, *ends = group.split()
            if not component[source].issuperset(ends):
                raise ValueError(("broken pin path", group))
        # The divider observes the command only. Neither the ADC nor
        # the coil may be connected directly to protected motor output.
        distinct = ["J502.1", "J414.1", "J503.1", "RC.U4.6", "J101.2", "J503.2", "RC.J8.2"]
        if len({id(component[p]) for p in distinct}) != len(distinct):
            raise ValueError("supply, sense or data domains bridged")
        if component["K701.A1"] & (component["J101.2"] | component["RC.U4.6"]):
            raise ValueError("command short to sense or motor output")
        ground = component["J503.2"]
        ttl = component["RC.J8.2"]
        for motor in ("J102", "J103", "J104"):
            if (motor + ".2" not in component["J703.2"] or motor + ".1" not in ground or
                    motor + ".3" not in ttl or motor + ".2" in supply):
                raise ValueError(("motor path", motor, drive, cutoff, relay))
        if ("J204.1" in supply) != audio or "J204.2" not in ground:
            raise ValueError("audio branch")
        if ("RC.J9.2" in supply) != (drive and cutoff):
            raise ValueError("independent cutoff bypass")
        if "RC.J1.17" not in component["CUT.J603.2"] or "RC.J1.2" not in component["CUT.J603.1"]:
            raise ValueError("fault loop")
        if component["CUT.J603.1"] & component["CUT.J603.2"]:
            raise ValueError("fault loop bypass")
        for hot in ("Split.POS_T", "J702.2", "J801.2", "J501.1", "J503.1", "J101.2", "J204.1", "RC.J9.2", "RC.J1.2"):
            shorts += bool(component[hot] & (ground | ttl))
        shorts += bool(ground & ttl)
        shorts += bool(component["J501.1"] & (supply | component["J101.2"] | component["J204.1"]))
        states += 1
    if shorts:
        raise ValueError(("shorts", shorts))
    return states, len(missing), shorts


states, missing, shorts = check(leads)
for cut in (input_return, main_return, ("Split.RET_T", "J501.2")):
    opened = [edge for edge in leads if edge != cut]
    if referenced(opened) or not referenced(opened, thin_return):
        raise ValueError(("thin return bypass control failed", cut))
mutations = [leads[:i] + leads[i+1:] for i in range(len(leads))]
mutations += [leads + [(a, b)] for a, b in wires(base.parent / "mates.csv")
              if a.startswith(("J412.", "J404."))]
mutations += [leads + [("RC.J9.2", "RC.J9.1")]]
mutations += [leads + [thin_return], [edge for edge in leads if edge != main_return] + [thin_return],
              [("RC.J8.2", "J105.1") if a == "RC.J8.2" else (a, b) for a, b in leads]]
for i in (0, 2, 5, 7, 9, 11, 13, 15):
    (a, b), (c, d) = leads[i:i+2]
    mutations.append(leads[:i] + [(a, d), (c, b)] + leads[i+2:])
for damaged in mutations:
    try:
        check(damaged)
    except ValueError:
        continue
    raise ValueError(("undetected", damaged))
# Inject bridges into the actual graph independently of schedule validation.
bridges = [("PSU.TB1.3","Split.RET"), ("J502.1", "J702.2"), ("J502.2", "J702.1"),
           ("FM.in", "FM.out"), ("FT.in", "FT.out"), ("FH.in", "FH.out"),
           ("J801.2", "J702.2"), thin_return, ("K701.11", "K701.14"), ("RC.J10.2", "J101.2"),
           ("RC.J10.1", "J101.1"), ("RC.U4.6", "J703.2"), ("F501.1", "F501.2"), ("J412.2", "J101.2"), ("CUT.K601.11", "CUT.K601.14"), ("RC.K1.11", "RC.K1.14"),
           ("J101.1", "J101.2"), ("J105.2", "J105.1"), ("J204.1", "J101.2"),
           ("CUT.J603.1", "CUT.J603.2"), ("J501.1", "J503.1")]
for bridge in bridges:
    try:
        check(leads, bridge)
    except ValueError:
        continue
    raise ValueError(("undetected bridge", bridge))
print("K701_command=RC_divider_only K701_weld=raw_input_live_with_command_off output_voltage=unmeasured")
print("input_return_open=isolated full_return_open=isolated forbidden_parallel_return=rejected")
print("graph_bridges_rejected=" + str(len(bridges)))
print("RC03-P4", f"states={states} connected_pairs={len(leads)+len(retained)} unassigned={missing} shorts={shorts}")
print("control_detected=disconnected", f"rejected_variants={len(mutations)}")
