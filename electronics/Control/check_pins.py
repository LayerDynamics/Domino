"""V15 wired module allocation and nominal breadboard grid. No hardware I/O."""
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parent


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


# Pico 2 header numbers from the module pinout, including gaps for returns.
PICO = {i: i + 1 + (i + 3) // 5 for i in range(16)}
PICO.update({16: 21, 17: 22, 18: 24, 19: 25})
C6 = {18: 10, 19: 9, 20: 8, 21: 7, 22: 6, 23: 5}
IDC = dict(zip(range(3, 19), [22,23,4,5,19,16,18,17,6,7,8,9,10,11,12,13]))


def audit(bus, link):
    used = {}

    def claim(pin, name):
        if pin in used:
            raise ValueError(f"{pin} shared by {name} and {used[pin]}")
        used[pin] = name

    for row in link:
        if row["stage"] == "ground":
            continue
        a = int(row["service"].split()[0][2:])
        b = int(row["motion"].split()[0][2:])
        if row["DevKitC header"] != f"J3.{C6[a]}" or int(row["Pico 2 pin"]) != PICO[b]:
            raise ValueError("interprocessor header mismatch")
        claim(f"C6.IO{a}", row["stage"])
        claim(f"Pico2.GP{b}", row["stage"])
    if len(used) != 8:
        raise ValueError("missing interprocessor assignment")
    if sorted(int(r["pin"]) for r in bus) != list(range(1,21)):
        raise ValueError("incomplete ribbon")
    for row in bus:
        i = int(row["pin"])
        if i not in IDC:
            continue
        pin = row["endpoint"]
        claim(pin, row["net"])
        expected = ("C6.IO" if i < 5 else "Pico2.GP") + str(IDC[i])
        if pin != expected:
            raise ValueError(f"{row['net']} requires {expected}")
    return used


def grid(spacing):
    # Five sockets on each side, inner columns three pitches apart.
    span = 4 + 3 + 4
    if (span-spacing) % 2 or span-spacing < 2:
        raise ValueError("no centered jumper column on each side")
    return (span-spacing)//2


if __name__ == "__main__":
    bus = rows(ROOT/"idc20.csv")
    link = rows(ROOT.parent/"bench_link.csv")
    pins = audit(bus, link)
    print("Control", len(pins), "distinct signal endpoints including reserved flow control")
    for pin, name in pins.items():
        pad = "J3." + str(C6[int(pin[5:])]) if pin.startswith("C6") else str(PICO[int(pin[8:])])
        print(pin, pad, name)
    print("Nominal free columns per side: C6", grid(9), "Pico 2", grid(7))
    for invalid in (lambda: grid(11), lambda: audit(bus[:-1], link),
                    lambda: audit([dict(r, endpoint="Pico2.GP0") if r["net"] == "PWM1"
                                   else r for r in bus], link)):
        try:
            invalid()
        except ValueError:
            continue
        raise AssertionError("invalid configuration passed")
    print("Rejected full-width, missing pin and UART/PWM collision")
