"""Check the Control ribbon and motion path in KiCad XML netlists."""
import csv
import sys
from pathlib import Path
from xml.etree.ElementTree import parse


def read(path):
    table = {}
    for net in parse(path).findall("nets/net"):
        nodes = net.findall("node")
        for node in nodes:
            key = node.attrib["ref"] + "." + node.attrib["pin"]
            if key in table:
                raise SystemExit(f"{path}: duplicate {key}")
            if key == "K1.12" and (len(nodes) != 1 or
                                   "no_connect" not in node.get("pintype", "").split("+")):
                raise SystemExit(f"{path}: K1.12 must be explicitly disconnected")
            table[key] = net.attrib["name"].lstrip("/")
    return table


def verify(table, expected):
    for key, net in expected.items():
        if table.get(key) != net:
            raise SystemExit(f"{key} expected {net}, got {table.get(key)}")


def main(directory):
    with Path(__file__).with_name("idc20.csv").open() as pins:
        rows = list(csv.DictReader(pins))
        bus = {int(row["pin"]): row["net"] for row in rows}
    if len(rows) != 20 or sorted(bus) != list(range(1, 21)) or len(set(bus.values())) != 18:
        raise SystemExit("Invalid IDC-20 assignments")
    backplane = read(directory / "Backplane.net.xml")
    carrier = read(directory / "RoboticsCarrier.net.xml")
    for board, table, connectors in (("Backplane", backplane, 3), ("RoboticsCarrier", carrier, 1)):
        for connector in range(1, connectors + 1):
            verify(table, {f"J{connector}.{pin}": net for pin, net in bus.items()})
        print(board, "IDC pins checked", 20 * connectors)
    torso = read(directory / "Torso.net.xml")
    check_motion(carrier, torso)
    print("Carrier gate, bus and Torso endpoints checked")
    negative_controls(carrier, torso)


def check_motion(carrier, torso):
    for ref, nets in {
        "U1": "TX_EN SERVO_TX GND TX_RAW VCTRL",
        "U4": "GND GND DIR TX_EN VCTRL MOTOR_SENSE",
        "R9": "MOTOR_OUT MOTOR_SENSE", "R10": "MOTOR_SENSE GND",
        "C4": "GND VCTRL",
        "U2": "DIR TTL GND SERVO_RX VCTRL",
        "U3": "ENABLE FAULT_N GND ARM VCTRL",
        "Q1": "ARM GND COIL_N",
        "R1": "DIR GND", "R2": "ENABLE GND", "R3": "FAULT_N GND",
        "R5": "TX_RAW TTL", "R7": "ARM GND", "R8": "TTL MOTOR_OUT",
        "D1": "MOTOR_OUT GND", "D2": "MOTOR_IN COIL_N",
        "J6": "GND HOME_N", "J7": "VCTRL FAULT_N",
        "J8": "GND TTL", "J9": "GND MOTOR_IN", "J10": "GND MOTOR_OUT",
    }.items():
        verify(carrier, {f"{ref}.{i}": net for i, net in enumerate(nets.split(), 1)})
    relay = {"K1.11": "MOTOR_IN", "K1.12": "unconnected-(K1-Pad12)", "K1.14": "MOTOR_OUT",
             "K1.A1": "MOTOR_IN", "K1.A2": "COIL_N"}
    verify(carrier, relay)
    if {key for key in carrier if key.startswith("K1.")} != relay.keys():
        raise SystemExit("Unexpected K1 relay pin")
    # J105 is the external side of R101. The three drives use the internal bus.
    verify(torso, {
        "J101.1": "RTN", "J101.2": "MOTOR_5V", "J105.1": "RTN", "J105.2": "DXL_TTL_EXT",
        "D101.1": "DXL_TTL_EXT", "D101.2": "RTN", "R101.1": "DXL_TTL_EXT", "R101.2": "DXL_TTL",
        "J102.3": "DXL_TTL", "J103.3": "DXL_TTL", "J104.3": "DXL_TTL",
    })


def negative_controls(carrier, torso):
    # Mutate copies of the actual exported nets after the unmodified pair passes.
    faults = [
        ({"Q1.3": "COIL"}, {}), ({"D1.1": "MOTOR_IN"}, {}),
        ({"D2.1": "COIL_N", "D2.2": "MOTOR_IN"}, {}),
        ({"K1.A2": "MOTOR_IN"}, {}), ({"K1.14": "MOTOR_IN"}, {}),
        ({"K1.12": "MOTOR_OUT"}, {}), ({"K1.1": "MOTOR_IN"}, {}),
        ({"J7.2": "GND"}, {}), ({"J8.2": "GND"}, {}),
        ({}, {"J105.2": "DXL_TTL"}), ({}, {"R101.2": "DXL_TTL_EXT"}),
        ({}, {"J104.3": "DXL_TTL_EXT"}),
    ]
    for rc_fault, torso_fault in faults:
        try:
            check_motion({**carrier, **rc_fault}, {**torso, **torso_fault})
        except SystemExit:
            continue
        raise AssertionError(f"Accepted invalid motion connection {rc_fault} {torso_fault}")
    print("Motion interface faults rejected", len(faults))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
