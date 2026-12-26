#!/usr/bin/env python3
"""UHP-200-12 horizontal, no spreader, 120 VAC nominal, installed Domino bay.

Source https://www.meanwell.co.uk/assets/pdf/UHP-200-spec.pdf pp 2, 3, 5, 6.
No published 120 VAC no-plate curve. Keep the old load ceiling only as a veto.
The 300 x 300 x 3 mm heat spreader is absent. Derating applies to current.
Also scale nominal power as a separate conservative design check at high trim.

Default reports required data and exits 2 without a closed-case trace.
--self-test checks arithmetic and injected failures only. --trace accepts CSV
from an independently reviewed, steady closed horizontal installation, with
columns assembly_sha256,unit,closed,horizontal,seconds,vac,hz,ac_w,amps,volts,air_c,tc_c.
vac is true RMS, hz is line frequency, ac_w is simultaneous real PSU input power.
Use 1 for true. air_c is local to the supply, tc_c at the marked case point.
Pass worst-case temperature uncertainty in C with --uncertainty. A passing
trace screens recorded samples only. Review dwell, calibration, altitude,
other heat sources, wire/terminal temperatures and safety independently.
"""
import argparse
import csv
import hashlib
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURRENT, HIGH = 12.0, 12.66
WATTS = CURRENT * HIGH


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def margins(air, case, amps=CURRENT, volts=HIGH):
    require(-30 <= air <= 70 and -30 <= case <= 90, "outside air or tc curve")
    require(0 < amps <= CURRENT and 0 < volts <= HIGH, "outside load envelope")
    # Historical conservative project cap only, never a measured 120 V rating.
    factor = .8 - .02 * max(0., air - 50.)
    return 16.7 * factor - amps, 200.4 * factor - amps * volts, 90. - case


def screen(rows, revision, uncertainty):
    require(uncertainty is not None and math.isfinite(uncertainty)
            and uncertainty > 0, "positive thermal uncertainty required")
    previous = None
    unit = None
    worst = (math.inf,) * 3
    soak = []
    count = 0
    for count, row in enumerate(rows, 1):
        require(row['assembly_sha256'] == revision, "stale assembly")
        require(row['closed'] == row['horizontal'] == '1', "wrong installation")
        if unit is None:
            unit = row['unit'].strip()
        require(unit and row['unit'].strip() == unit, "mixed or missing unit")
        t, vac, amps, volts, air, tc = (float(row[k]) for k in
            ('seconds', 'vac', 'amps', 'volts', 'air_c', 'tc_c'))
        require(math.isfinite(t) and t >= 0 and (previous is None or t > previous),
                "invalid sample time")
        require(previous is None or t-previous <= 60, "sample gap over one minute")
        previous = t
        # Controlled 120 V / 60 Hz test. Keep the existing 120 V upper bound.
        require(119.9 <= vac <= 120, f"sample {count} outside 120 VAC test band ({vac})")
        hz, ac_w = float(row['hz']), float(row['ac_w'])
        require(59.9 <= hz <= 60.1, f"sample {count} outside 60 Hz test band")
        dc_w = amps * volts
        require(math.isfinite(ac_w) and ac_w > dc_w > 0,
                f"sample {count} invalid AC/DC power balance")
        require(air - uncertainty >= 0 and air + uncertainty <= 50,
                "outside 0–50 C voltage temperature coefficient range")
        require(tc - uncertainty >= -30, "below case range")
        margins(air + uncertainty, tc + uncertainty, amps, volts)
        # Evaluate project peak at every measured temperature, even at idle.
        m = margins(air + uncertainty, tc + uncertainty)
        require(min(m) > 0, "no positive thermal reserve")
        worst = tuple(map(min, worst, m))
        require(11.974575 <= volts <= HIGH, "supply outside Option A range")
        # Project screening protocol. A nominal-current soak does not prove
        # full high-corner dissipation or replace the load-step tests.
        if 11.99 <= amps <= CURRENT:
            soak.append((t, air, tc, dc_w, vac, ac_w, hz))
        else:
            soak.clear()
    require(soak and soak[-1][0]-soak[0][0] >= 1800, "need 30 min continuous nominal load")
    # Retain the sample bracketing the start of the final ten minutes.
    # Dropping it can silently shorten stability coverage by almost a minute.
    start = max(i for i, row in enumerate(soak) if row[0] <= soak[-1][0]-600)
    tail = soak[start:]
    for column in (1,2):
        values = [row[column] for row in tail]
        require(max(values)-min(values) <= 1, "temperature not stable over final ten minutes")
        # A slow steady rise can stay inside the span limit. Noisy traces
        # still require independent trend review against meter resolution.
        require(not (values[-1] > values[0] and
                     all(a <= b for a, b in zip(values, values[1:]))),
                "temperature still rising, extend soak")
    line = [row[4] for row in soak]
    require(max(line) == 120, "no 120 VAC sample at nominal load")
    print(f"soak_s={soak[-1][0]-soak[0][0]:.1f} vac_min={min(line):.3f} vac_max={max(line):.3f} "
          f"hz_min={min(r[6] for r in soak):.3f} hz_max={max(r[6] for r in soak):.3f} "
          f"ac_peak_W={max(r[5] for r in soak):.3f} dc_min_W={min(r[3] for r in soak):.3f} "
          f"dc_peak_W={max(r[3] for r in soak):.3f} peak_loss_W={max(r[5]-r[3] for r in soak):.3f} "
          f"min_efficiency_pct={100*min(r[3]/r[5] for r in soak):.2f} "
          f"air_margin_C={50-max(r[1] for r in soak)-uncertainty:.3f}")
    return count, worst


def self_test():
    a, w, c = margins(50, 85)
    require(abs(a - 1.36) < 1e-9 and abs(w - 8.4) < 1e-9 and c == 5,
            "incorrect reference curve")
    require(margins(53, 80)[1] < 0 and margins(55, 80)[0] < 0,
            "missing high temperature derating")
    sample = dict(unit='fixture', assembly_sha256='test', closed='1',
                  horizontal='1', seconds=0, vac=120, hz=60, ac_w=165, amps=12, volts=12.30,
                  air_c=49, tc_c=85)
    def check(**changes):
        return screen([dict(sample,seconds=t) for t in range(0,1800,60)] + [dict(sample, seconds=1800) | changes], 'test', 1)
    require(check()[1][2] == 4, "missing sensor uncertainty")
    for volts in (12.3,12.63525,12.66):
        check(volts=volts)
    try:
        screen([sample,dict(sample,seconds=1)],'test',1)
    except ValueError:
        pass
    else:
        raise ValueError("accepted one-second trace")
    controls = [dict(vac=119), dict(hz=50), dict(ac_w=140), dict(seconds=1750), dict(tc_c=87), dict(amps=10), dict(volts=11.90), dict(tc_c=89), dict(air_c=49.1), dict(tc_c=math.nan),
                dict(closed='0'), dict(horizontal='0'), dict(amps=12.01),
                dict(volts=12.67), dict(seconds=0), dict(assembly_sha256='old')]
    for bad in controls:
        try:
            check(**bad)
        except ValueError:
            continue
        raise ValueError(f"missed control {bad}")
    times = [*range(0, 1801, 60), 1830]
    for drift in (False, True):
        rows = [dict(sample, seconds=t, tc_c=85 + (t/3000 if drift else 2*(t == 1200)))
                for t in times]
        try:
            screen(rows, 'test', 1)
        except ValueError as error:
            require(('still rising' if drift else 'not stable') in str(error),
                    f"unexpected stability failure: {error}")
            continue
        raise ValueError("accepted incomplete stability interval or ongoing rise")
    print(f"Thermal arithmetic only, rejected_controls={len(controls)+3}")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--self-test', action='store_true')
    mode.add_argument('--trace', type=Path)
    parser.add_argument('--uncertainty', type=float)
    args = parser.parse_args()
    with (ROOT / 'electronics/DominoP4/BOM.csv').open() as f:
        parts = [r['Part'] for r in csv.DictReader(f) if r['References'] == 'PSU']
    require(parts == ['UHP-200-12'], "wrong installed supply")
    revision = hashlib.sha256((ROOT / 'mechanical/domino-p4-electronics.FCStd').read_bytes()).hexdigest()
    print('assembly_sha256=' + revision)
    print(f"Required 120 VAC 60 Hz closed installation. DC design ceiling {WATTS:.2f} W.")
    if args.self_test:
        print("SYNTHETIC controls only")
        self_test()
        return 0
    if not args.trace:
        print("OPEN missing closed-case temperature trace")
        return 2
    with args.trace.open() as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        require(len(fields) == len(set(fields)), "duplicate CSV columns")
        count, (_, _, c) = screen(reader, revision, args.uncertainty)
    print(f"Recorded samples only n={count} tc_margin_C={c:.3f}")
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, TypeError, OSError, csv.Error) as error:
        raise SystemExit(f"Thermal screen rejected input: {error}")
