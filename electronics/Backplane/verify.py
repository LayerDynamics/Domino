"""Run with Python 3.10+ and KiCad 10 CLI. Checks read-only design files."""
import json
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import os
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
IDC = ("GND VCTRL CTRL_TX CTRL_RX SDA SCL MOSI MISO SCK CS_N "
       "PWM1 PWM2 SERVO_TX SERVO_RX DIR ENABLE FAULT_N HOME_N GND GND")
BOARDS = {
    "Backplane": dict(J1=IDC, J2=IDC, J3=IDC, J4="GND CTRL_TX", J5="GND VCTRL SDA SCL",
                      J6="GND BUS5", J7="GND CTRL5", J8="GND SYS5",
                      F1="CTRL5_FUSED BUS5", F2="BUS5 SYS5_FUSED",
                      U1="CTRL5_VCAP GND CTRL5_FUSED CTRL5 CTRL5_GATE CTRL5_FUSED",
                      U2="SYS5_VCAP GND SYS5_FUSED SYS5 SYS5_GATE SYS5_FUSED",
                      Q1="CTRL5_FUSED CTRL5_FUSED CTRL5_FUSED CTRL5_GATE CTRL5",
                      Q2="SYS5_FUSED SYS5_FUSED SYS5_FUSED SYS5_GATE SYS5",
                      C1="GND BUS5", C2="GND CTRL5", C3="GND SYS5",
                      C4="CTRL5_VCAP CTRL5_FUSED", C5="SYS5_VCAP SYS5_FUSED",
                      D1="BUS5 GND"),
    "RoboticsCarrier": dict(
        J1=IDC, J2="GND CTRL_TX CTRL_RX", J3="GND VCTRL SDA SCL",
        J4="GND VCTRL MOSI MISO SCK CS_N", J5="GND PWM1 PWM2", J6="GND HOME_N",
        J7="VCTRL FAULT_N", J8="GND TTL", J9="GND MOTOR_IN", J10="GND MOTOR_OUT",
        U1="TX_EN SERVO_TX GND TX_RAW VCTRL", U2="DIR TTL GND SERVO_RX VCTRL",
        U4="GND GND DIR TX_EN VCTRL MOTOR_SENSE", C4="GND VCTRL",
        R9="MOTOR_OUT MOTOR_SENSE", R10="MOTOR_SENSE GND",
        U3="ENABLE FAULT_N GND ARM VCTRL", Q1="ARM GND COIL_N",
        K1={"11": "MOTOR_IN", "12": "unconnected-(K1-Pad12)", "14": "MOTOR_OUT",
            "A1": "MOTOR_IN", "A2": "COIL_N"},
        R1="DIR GND", R2="ENABLE GND", R3="FAULT_N GND", R4="HOME_N VCTRL",
        R5="TX_RAW TTL", R6="SERVO_RX VCTRL", R7="ARM GND", R8="TTL MOTOR_OUT",
        C1="GND VCTRL", C2="GND VCTRL", C3="GND VCTRL",
        D1="MOTOR_OUT GND", D2="MOTOR_IN COIL_N")
}


def compare(expected, actual):
    return {pin: (expected.get(pin), actual.get(pin)) for pin in expected.keys() | actual.keys()
            if expected.get(pin) != actual.get(pin)}


def check(name, pins, out):
    source = BASE / name / name
    sch = source.with_suffix(".kicad_sch")
    pcb = source.with_suffix(".kicad_pcb")

    def run(op, path, suffix):
        report = out / (name + suffix)
        result = subprocess.run(["kicad-cli", *op.split(), "-o", report, path],
                                text=True, capture_output=True)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        return report

    xml = ET.parse(run("sch export netlist --format kicadxml", sch, ".xml"))
    expected = {}
    for ref, nets in pins.items():
        if isinstance(nets, dict):
            for pin_id, net in nets.items():
                expected[f"{ref}.{pin_id}"] = net
        else:
            for i, net in enumerate(nets.split(), 1):
                expected[f"{ref}.{i}"] = net
    actual = {}
    for net in xml.findall("./nets/net"):
        for node in net.findall("node"):
            pin = node.get("ref") + "." + node.get("pin")
            if pin in actual:
                raise ValueError(f"duplicate {pin}")
            actual[pin] = net.attrib["name"].removeprefix("/")
    if diff := compare(expected, actual):
        raise ValueError(f"{name} pin differences (expected, actual) {diff}")
    for ref, part in ({"U1": "126", "U2": "125", "U3": "08", "U4": "97"} if "U4" in pins else {}).items():
        mpn = xml.findtext(f"./components/comp[@ref='{ref}']/fields/field[@name='MPN']")
        if mpn != f"SN74LVC1G{part}DBVR":
            raise ValueError(f"{ref} unexpected order code {mpn}")
    if "U4" in pins:
        for ref, value in {"R5": "330", "J1": "BP03 CTRL", "R9": "4k7", "R10": "10k", "C4": "100n"}.items():
            if xml.findtext(f"./components/comp[@ref='{ref}']/value") != value:
                raise ValueError(f"{ref} incorrect carrier component value")
        # TI SN74LVC1G97 Table 7-1. C selects A when high, B when low.
        for direction in (False, True):
            for rail in (False, True):
                levels = {"GND": False, "VCTRL": True, "DIR": direction, "MOTOR_SENSE": rail}
                selected = "U4.3" if levels[actual["U4.6"]] else "U4.1"
                levels[actual["U4.4"]] = levels[actual[selected]]
                if levels[actual["U1.1"]] != (direction and rail):
                    raise ValueError("TX enable does not follow direction AND switched rail")
    broken = actual.copy()
    del broken["J1.3"]
    swapped = actual | {"J1.3": actual["J1.4"], "J1.4": actual["J1.3"]}
    shorted = {pin: ("GND" if net == "VCTRL" else net) for pin, net in actual.items()}
    controls = {"disconnect": broken, "swap": swapped, "short": shorted}
    detected = [case for case, test in controls.items() if compare(expected, test)]
    if len(detected) != len(controls):
        raise ValueError("pin checker missed a negative control")
    erc = json.loads(run("sch erc --format json", sch, ".erc").read_text())
    drc = json.loads(run("pcb drc --refill-zones --schematic-parity --format json", pcb, ".drc").read_text())
    errors = [v for s in erc["sheets"] for v in s["violations"]]
    errors += drc["violations"] + drc["unconnected_items"] + drc["schematic_parity"]
    if errors:
        raise ValueError(errors)
    print(name)
    print("mapped_pads=", len(actual), sep="")
    print("connected_pads=" + str(sum(not net.startswith("unconnected-") for net in actual.values())))
    print("control_detected=" + ",".join(detected))
    print("unconnected=" + str(len(drc["unconnected_items"])))
    print("drc_errors=" + str(len(drc["violations"])))
    print("erc_and_parity=clean")


if __name__ == "__main__":
    base = Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'board-check'
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as folder:
        for board, pinmap in BOARDS.items():
            check(board, pinmap, Path(folder))
