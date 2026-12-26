"""Conditional UHP split-demand and Motor51 fault regression using the P54 decks.

Run from the repository root. Split voltages already include the common
loop drop. The independent buck output and failed-high decks retain P54's
regulator and fault assumptions. This is not hardware qualification.
"""
import argparse
import hashlib
import math
import os
from pathlib import Path
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
P54 = runpy.run_path(str(HERE / "p4-power54-rails.py"))
P52 = P54["P52"]
ensure, compare = P54["ensure"], P54["compare"]


def demand(folder):
    # Preserve the extra TI Kmin sensitivity from P54 overload() in addition
    # to the P52 current limits. Neither is a measured trip threshold.
    guard = {s: 2970 / (P52["P51"]["ILM"][s] * 1.001) for s in ("h", "m")}
    ensure(math.isclose(P52["PANEL_SPEC"]["WIRE_TARGET"], .220), "FH aged budget")
    # Symmetric ripple and a 25 C temperature offset are screening assumptions.
    spec = P52["PANEL_SPEC"]
    trim = spec["TRIM"]
    span = trim * (.01 + 25 * .0003) + .120
    low = trim - span - .0023 * 12
    high = trim + span
    ensure(11.88 < low < high < 12.66, (low, high))
    ensure(12.66 - high >= .0145, "upper source reserve")
    print("Calculated loaded split floor V", low, "unloaded ceiling V", high)
    for vin in (11.70, 11.85, 11.88, low, 12.00, 12.30, trim, high, 12.66):
        samples = []
        for step in (2, 1):
            v, faults = P52["run"](folder, f"split_{vin:.5f}_", step, vin=vin,
                                    pair=.220, servo=5.22, motor_v=P54["vout"](1),
                                    split=True, inlet_pair=0)
            samples.append(v)
            ensure(not faults and abs(v["split_v"] - vin) < .000051, (vin, faults, v))
            margin = {s: guard[s] - v[s] for s in guard}
            print("split_V", vin, "step_us", step, "TI reserve A", margin)
            ensure(margin["m"] > 0, ("motor overload", vin, margin))
            ensure((margin["h"] > 0) == (vin != 11.70), ("head sensitivity", vin, margin))
            if vin == 11.85:
                ensure(v["m"] > P52["P51"]["bounds"](1020)[0], "legacy R707 undetected")
        compare(*samples, {"mid_time": 2e-6, "gate_time": 2e-6})
    spec = P52["PANEL_SPEC"]
    ensure(math.isclose(spec["check_j3_source"](trim-span, high, spec["TRUNK_MOHM"], 12),low), "source drift")
    previous_low = 12.30*(1-.0175)-.120
    # Let the motor settle, then add or remove an independent test load in 10 us.
    for tag, r, stimulus, expected in [
        ("baseline", .0025, (4.95,0), set()), ("load", .0023, (0,4.95), set()), ("release", .0023, (4.95,0), set()),
        ("prior_release", .0023, (4.95,0), set()), ("prior_load", .0023, (0,4.95), set()),
        ("former", .006, (4.85,0), {"h"}), ("excess", .0023, (5.2,5.2), {"total"})]:
        samples = []
        for step in (2,1):
            v, faults = P52["run"](folder, "trunk_"+tag, step,
                    vin=trim-span if tag in ("load","release") else previous_low,
                    pair=.220, servo=5.22, motor_v=P54["vout"](1), split=True,
                    inlet_pair=r, stress_a=stimulus)
            samples.append(v)
            ensure(set(faults)==expected,(tag, faults))
            ensure((v["h"] < guard["h"]) == (tag!="former") and v["m"] < guard["m"],tag)
            if tag == "baseline":
                ensure(abs(guard["h"] - v["h"] - .007166) < .00002, "previous reserve drift")
            elif not expected:
                ensure(11.95 < v["total"] < 12 and v["split_v"] >= (low if tag in ("load","release") else previous_low-.0023*12),tag)
            if tag == "prior_release":
                ensure(abs(guard["h"]-v["h"]-.0109958)<.00002, "original reserve drift")
            if tag == "release":
                ensure(guard["h"] - v["h"] > .014, "release reserve regression")
            print(tag, "head reserve A",guard["h"]-v["h"])
        compare(*samples, {"mid_time":2e-6,"gate_time":2e-6})
    print("Rejected 11.70 V under head current guard and previous R707 at 11.85 V")
    release_sensitivity(folder, spec, guard)
    distribution(folder, spec, guard)


def distribution(folder, spec, guard):
    # Full loop upstream as in the 220 mOhm reference. Test the measured
    # acceptance ceiling separately from the model based on saved lengths.
    cases = {key: sum(losses)+spec["BUILD_FIXED"]+spec["AGING_OHM"]
             for key,losses in spec["distribution_limits"]().items()}
    spec["copper_screen"]()
    for branch, pair in cases.items():
        # 3 and 11 mOhm excess reproduce the intermediate and legacy fixed budgets.
        slack = spec["BUILD_AGED"] - pair
        for age,extra in [(0.,0.),(.100,0.),(.100,slack),(.103,0.),(.111,0.)]:
            for stimulus in ((0,4.95),(4.95,0)):
                results = []
                for step in (2,1):
                    v,faults = P52["run"](folder,f"fixed_{branch}_{age}_{extra}_{stimulus[0]}_",step,
                        vin=spec["UHP_LOW"], pair=pair-spec["AGING_OHM"]+age+extra, servo=5.22,
                        motor_v=P54["vout"](1),split=True,inlet_pair=spec["TRUNK_MOHM"]/1000,
                        stress_a=stimulus,head=P52["HEAD"]*1.005,head_path=branch,
                        aging=age,screened=True,tail_extra=extra)
                    results.append(v)
                    reserve = 1000*(guard["h"]-v["h"])
                    print("distributed fixed",branch,age,extra,stimulus,step,"reserve_mA",reserve)
                    ensure(not faults and v["total"]<12 and v["m"]<guard["m"] and
                           v["split_v"]>=spec["SOURCE"] and (age>.100 or reserve>7),(branch,faults,v))
                    if age>.100 and branch=="HeadAudio" and stimulus[0]:
                        ensure((0 < reserve < 7) if age==.103 else reserve<0, ("sensitivity",reserve))
                compare(*results, {"mid_time":2e-6,"gate_time":2e-6})
    cases["ceiling"] = .215
    cases["intermediate"] = .207
    cases["fixed_limit"] = spec["BUILD_AGED"]
    ensure(math.isclose(spec["BUILD_FIXED"], .0578) and
           math.isclose(spec["SWITCHES"], .0534) and
           math.isclose(cases["fixed_limit"], .204), "fixed path or switch drift")
    # Isolate routing benefit at the old conductor rates and identical contacts.
    previous = .218145371968502  # c9499e14 installed_head_ohms incl fixed and aging
    current = max(map(sum,spec["installed_head_ohms"]().values()))+spec["FIXED_HOT_OHM"]+spec["AGING_OHM"]
    ensure(current < previous-.0003 and math.isclose(cases["ceiling"],.215), "wire reduction")
    cases.update(original_route=previous, shorter_route=current)
    for name,pair in cases.items():
        for factor in (1.,1.005):
            samples = []
            for step in (2,1):
                v,faults = P52["run"](folder,f"distribution_{name}_{factor}_",step,
                    vin=spec["UHP_LOW"], pair=pair, servo=5.22, motor_v=P54["vout"](1),
                    split=True, inlet_pair=spec["TRUNK_MOHM"]/1000,
                    stress_a=(4.95,0),head=P52["HEAD"]*factor)
                samples.append(v)
                reserve = 1000*(guard["h"]-v["h"])
                print("distribution",name,pair,factor,step,"reserve_mA",reserve,"peak_A",v["total"])
                ensure(not faults and 11.95<v["total"]<12 and v["m"]<guard["m"] and
                       v["split_v"]>=spec["SOURCE"],(name,faults,v))
                if name in ("original_route","shorter_route"):
                    ensure((reserve>0)==(factor==1.),(name,reserve))
                elif name != "ceiling":
                    ensure(reserve > (24 if factor == 1. else 7.), (name,reserve))
                else:
                    ensure(reserve>(18 if factor==1. else 1.),(name,reserve))
            compare(*samples, {"mid_time":2e-6,"gate_time":2e-6})


def release_sensitivity(folder, spec, guard):
    """Bracket sensitivity without changing ILM or qualifying a new harness."""
    # HEAD already includes modeled worst loads. Additional demand represents
    # model error, not a claimed component tolerance or an accepted overload.
    # The 200 mOhm comparison retains the same switches, fuse and fixture.
    for tag, pair, factor, positive in (
        ("trim_error", spec["WIRE_TARGET"], 1.005, False),
        ("trim_factory", .080 + spec["AGING_OHM"], 1., True),
        ("trim_factory_error", .080 + spec["AGING_OHM"], 1.01, True),
        ("aged_error", spec["WIRE_TARGET"], 1.005, False),
        ("candidate", .200, 1., True),
        ("candidate_error", .200, 1.005, True),
        ("candidate_limit", .200, 1.010, False),
        # Keep the full aging increment. This requires an 80 mOhm new
        # hot pair and is a procurement screen, not a measured assembly.
        ("lower_loss", .080 + spec["AGING_OHM"], 1., True),
        ("lower_loss_error", .080 + spec["AGING_OHM"], 1.010, True),
    ):
        samples = []
        for step in (2, 1):
            v, faults = P52["run"](
                folder, "sensitivity_" + tag, step,
                vin=spec["UHP_LOW"] if tag.startswith("trim_") else 12.30*(1-.0175)-.120,
                pair=pair, servo=5.22, motor_v=P54["vout"](1), split=True,
                inlet_pair=spec["TRUNK_MOHM"]/1000, stress_a=(4.95, 0),
                head=P52["HEAD"] * factor)
            samples.append(v)
            reserve = guard["h"] - v["h"]
            print(tag, "FH ohm", pair, "head W", P52["HEAD"] * factor,
                  "guard reserve mA", reserve * 1000, "total A", v["total"])
            ensure(not faults and v["total"] < 12 and v["m"] < guard["m"],
                   (tag, faults, v))
            ensure(reserve > 0 if positive else reserve < 0, (tag, reserve))
        compare(*samples, {"mid_time": 2e-6, "gate_time": 2e-6})
    print("Sensitivity only: 220 mOhm fails the added 0.5% head demand guard;"
          " 200 mOhm recovers it but fails at 1%. Physical bounds unresolved.")


def protection(folder):
    P54["welded_contact"](folder)
    ensure(P54["VHI"] == 12.66, "failed-high stress voltage changed")
    for name, extra in (("installed", {}), ("PG low", {"hold": True}),
                        ("excess copper", {"copper": 21})):
        case = folder / name.replace(" ", "_")
        case.mkdir()
        kw = dict(amps=5.22, pair=.024, copper=12, c=352, esr=3)
        kw.update(extra)
        a = compare(*(P54["sequence"](case, t, **kw) for t in (.2, .1)), {"dropout": 1e-6})
        print(name, "J101 minimum V", a["rail"], "peak A", a["peak"])
        ensure(a["pre"] < 1e-4 and a["dropout"] < 1e-6 and a["raw_overshoot"] < 5.39, a)
        if name == "PG low":
            ensure(a["peak"] < 1e-6 and a["rail"] < 1e-4, a)
        else:
            ensure(a["peak"] < 6585 * .90 / (976 * 1.001) and -a["buck_load"] < 8, a)
            ensure((a["rail"] >= 4.85) == (name == "installed"), a)
    for name, kw in (("severe", dict(stored=True, **P54["STRESS"])),
                     ("release_522", dict(stored=True, load=5.22, **P54["STRESS"])),
                     ("bypass", dict(disabled=True))):
        case = folder / name
        case.mkdir()
        results, lines = P54["run_fault"](case, name, kw)
        for line in lines:
            print(line)
        if name != "bypass":
            print(name, "max protected endpoint V",
                  max(max(m["terminal"], m["peak"]) for _, _, m in results))


def controlled_head(folder):
    spec = P52['PANEL_SPEC']
    vals,pins = P52['netlist'](folder,'Panel51')
    ensure(vals['C53']=='47n C0G' and vals['R55']=='2670' and
           pins['C53.1']==pins['U52.7'] and pins['C53.2']==pins['U52.8'], 'panel slew path')
    guard = 2970/(P52['P51']['ILM']['h']*1.001)
    for branch,losses in spec['distribution_limits']().items():
        slack = .204-sum(losses)-spec['BUILD_FIXED']-.100
        edges = {}
        for case,nf,slow,delay,edge in [
                ('original',33,False,None,79),('held',47,False,None,79),
                ('old_timed',33,False,0,79),('timed',47,False,0,79),
                ('old_overlap',33,False,25,79),('matched',47,False,25,79),
                ('coincident',47,False,10,79),('slow',47,True,0,79),
                ('post',47,True,0,410)]:
            duration,peak,steady = P52['head_ramp'](nf,slow)
            results=[]
            for step in (2,1):
                v,faults=P52['run'](folder,f'lcd_{branch}_{case}_',step,
                    vin=spec['UHP_LOW'], pair=.204, servo=5.22, motor_v=P54['vout'](1),
                    split=True,inlet_pair=spec['TRUNK_MOHM']/1000,
                    stress_a=(4.95,0),head=peak*1.005,head_path=branch,
                    aging=.100,screened=True,tail_extra=slack,slow=slow,
                    lcd=None if delay is None else (nf,slow,delay),edge_ms=edge)
                results.append(v)
                reserve=1000*(guard-v['h'])
                print('C53',branch,case,step,'rise_ms',duration,'peak_A',v['h'],'reserve_mA',reserve)
                ensure(not faults and v['total']<12 and v['split_v']>=spec['SOURCE']
                       and v['m']<2970/(P52['P51']['ILM']['m']*1.001),(case,faults,v))
                if case=='original':
                    ensure(abs(reserve-7.7058)<.05,'legacy demand drift')
                elif nf==47:
                    ensure(reserve>18,(case,reserve))
                if delay is not None:
                    ensure(v['settled']>3 and min(v['loaded_remote'],v['loaded_out'],v['min_remote'])>=10.8,
                           ('loaded voltage or missing load',case,v))
                    edges[case,step]=v['edgepeak']
                    if case=='matched':
                        ensure(edges['old_overlap',step]-v['edgepeak']>.012,'coincident gain')
                    if case in ('timed','post'):
                        ensure(abs(edges['old_timed',step]-v['edgepeak'])<.0001,'settled drift')
            compare(*results, {'mid_time':2e-6,'gate_time':2e-6})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'uhp-fault')
    base = parser.parse_args().out.expanduser().resolve()
    ensure(base.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()), "Place evidence under ~/.domino")
    base.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=base))
    print(folder, flush=True)
    files = [Path(__file__), *(HERE / f"p4-power{i}-rails.py" for i in (52, 53, 54)),
             P52["POWER"] / "Startup51/head-copper.json", P52["POWER"] / "Startup51/Startup51.kicad_pcb", P52["MODEL"], P52["POWER"] / "Panel51/check.py"]
    files.extend(P52["POWER"] / "Panel51" / ("Panel51.kicad_"+suffix) for suffix in ("pcb","sch"))
    files.extend(P52["POWER"] / b / (b + ".kicad_sch") for b in ("Motor51", "Startup51"))

    def hashes():
        return {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in files}

    before = hashes()
    print(before)
    values, pins = P52["netlist"](folder, "Motor51")
    sv, sp = P52["netlist"](folder, "Startup51")
    P54["verify"]({**values, **sv}, {**pins, **sp})
    controlled_head(folder)
    demand(folder)
    protection(folder)
    ensure(before == hashes(), "Inputs changed during regression")
    print("PASS conditional split demand and motor protection. Physical qualification open.")


if __name__ == "__main__":
    main()
