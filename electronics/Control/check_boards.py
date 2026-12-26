"""Run with KiCad's Python interpreter and kicad-cli on PATH."""
import csv
import subprocess
import tempfile
from pathlib import Path

import pcbnew as pcb

ROOT = Path(__file__).resolve().parent


def require(valid, detail):
    if not valid:
        raise ValueError(detail)


def inspect(name, out):
    project = ROOT / name / name
    for args, ext in [(["sch", "erc"], "sch"),
                      (["pcb", "drc", "--schematic-parity", "--all-track-errors",
                        "--refill-zones"], "pcb")]:
        report = out / f"{name}.{ext}.rpt"
        result = subprocess.run(["kicad-cli", *args, "--exit-code-violations",
                                 "-o", str(report), str(project.with_suffix(".kicad_" + ext))])
        if result.returncode:
            raise RuntimeError(report.read_text() if report.exists() else args)
    board = pcb.LoadBoard(str(project.with_suffix(".kicad_pcb")))
    if name == "Module":
        cutouts = [(d.GetStart().x, d.GetStart().y, d.GetEnd().x, d.GetEnd().y)
                   for d in board.GetDrawings() if d.GetLayer() == pcb.Edge_Cuts]
        require((53835000, 128500000, 72835000, 137650000) in cutouts,
                "MC01 antenna cutout does not match the assembly")
        print("Module antenna cutout 19 x 9.15 mm, south edge Y 87.65 mm")
    print(name, board.GetCopperLayerCount(), "copper layers,", len(board.GetTracks()), "tracks and vias")
    pins = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            key = (fp.GetReference(), pad.GetNumber())
            pos = pad.GetPosition()
            pins[key] = (pad.GetNetname().lstrip("/"), pos.x, pos.y, fp.IsFlipped(),
                         pad.GetProperty() == pcb.PAD_PROP_CASTELLATED)
    return pins


def check(module, socket, bus):
    require(len(bus) == 20, "missing IDC pins")
    for pin, label in enumerate(bus, 1):
        num = str(pin)
        a, b = module["J5", num], socket["J1", num]
        edge = module["J6" if pin % 2 else "J7", str((pin + 1) // 2)]
        require(a[0] == b[0] == edge[0] == socket["J2", num][0] == label, (pin, label))
        require(a[3] and not b[3], "wrong mating side")
        require((b[1]-a[1], b[2]-a[2]) == (6665000, -42770000), ("mating offset", pin))
        require(edge[4] and edge[1] == (76670000 if pin % 2 else 50000000)
                and edge[2] == 103340000 + 2540000 * ((pin-1)//2), ("edge pad", pin))

    # Physical header positions, counting north to south on the component side.
    endpoints = {
        "J1": "P_TX P_RX GND P_CTS P_RTS SDA SCL GND PWM1 PWM2 SERVO_TX SERVO_RX GND DIR ENABLE FAULT_N HOME_N GND - -",
        "J2": "- - GND - VCTRL - - - - - - - GND - - MOSI SCK GND CS_N MISO",
        "J3": "- - - - - - - - - - - - - - GND -",
        "J4": "GND - - - CTRL_RX CTRL_TX P_RTS P_CTS P_TX P_RX - GND - - GND -",
    }
    for ref, nets in endpoints.items():
        for i, expected in enumerate(nets.split(), 1):
            actual = module[ref, str(i)][0]
            require(actual.startswith("unconnected-") if expected == "-" else actual == expected,
                    (ref, i, actual, expected))
    for left, right, span in [("J1", "J2", 17780000), ("J3", "J4", 22860000)]:
        for i in range(len(endpoints[left].split())):
            a, b = module[left, str(i+1)], module[right, str(i+1)]
            require(b[1]-a[1] == span and a[2] == b[2] == module[left, "1"][2]+i*2540000,
                    ("header pitch", left, i+1))


if __name__ == "__main__":
    with (ROOT / "idc20.csv").open() as f:
        bus = [r["net"] for r in csv.DictReader(f)]
    with tempfile.TemporaryDirectory() as temp:
        module = inspect("Module", Path(temp))
        socket = inspect("Socket", Path(temp))
    check(module, socket, bus)
    print("Module and Socket agree at all 20 mating pins and edge contacts")
    for key, index, value in [(("J1", "2"), 0, "GND"), (("J1", "1"), 1, 0),
                              (("J1", "3"), 3, True)]:
        mutated = dict(socket)
        row = list(mutated[key])
        row[index] = value
        mutated[key] = tuple(row)
        try:
            check(module, mutated, bus)
        except ValueError:
            continue
        raise AssertionError((key, index, value))
    print("Rejected wrong supply, displaced pad and flipped socket")
