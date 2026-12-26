"""Compile and check the Domino candidate against a read-only UNO Q snapshot."""
import argparse
import hashlib
import re
import subprocess
import os
from pathlib import Path

SOURCE = Path(__file__).with_name("domino-mi2s0.dtso")
VENDOR = "/boot/efi/dtb/qcom/qrb2210-arduino-imola-carrier-media-"


def run(*args):
    return subprocess.check_output(args)


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def properties(path):
    """Read canonical properties including every pre-existing phandle and pin state."""
    text = run("dtc", "-q", "-I", "dtb", "-O", "dts", "-s", path).decode()
    nodes = {}
    stack = []
    for line in text.splitlines():
        value = line.strip()
        if value.endswith(" {"):
            stack.append(value.split()[-2])
            node = "/" + "/".join(stack[1:])
            nodes[node] = {}
        elif value == "};":
            stack.pop()
        elif stack and value:
            key, _, data = value.rstrip(";").partition(" = ")
            nodes["/" + "/".join(stack[1:])][key] = data
    check(not stack, "malformed tree")
    return nodes


def ints(s):
    return [int(x, 0) for x in s.strip("<>").split()]


def verify(before_path, candidate):
    before = properties(before_path)
    merged = properties(candidate)
    check('"arduino,imola"' in before["/"]["compatible"], "wrong board")
    for node, fields in before.items():
        for k, v in fields.items():
            check(merged[node][k] == v, f"modified {node} {k}")
    def sym(key):
        return merged["/__symbols__"][key].strip('"')
    def handle(key):
        return ints(merged[sym(key)]["phandle"])[0]
    check(merged[sym("sound")]["compatible"] == '"qcom,qrb2210-sndcard"', "wrong card")
    dais = sym("q6afedai")
    for node, fields in before.items():
        if node.startswith(dais + "/"):
            check(ints(fields["reg"])[0] not in (16, 17), "occupied primary backend")
        if node.endswith("/cpu") and "sound-dai" in fields:
            check(ints(fields["sound-dai"]) not in ([handle("q6afedai"), 16],
                    [handle("q6afedai"), 17]), "duplicate sound link")
    for direction, port, line, codec in (("playback", 16, 0, "domino_amp"),
                                          ("capture", 17, 1, "domino_mics")):
        node = merged[f"{dais}/dai@{port:x}"]
        check(ints(node["reg"]) == [port], "port mismatch")
        check(ints(node["qcom,sd-lines"]) == [line], "wrong data line")
        link = sym("sound") + "/domino-" + direction + "-dai-link"
        cpu = merged[link + "/cpu"]
        check(ints(cpu["sound-dai"]) == [handle("q6afedai"), port], "CPU link")
        check(ints(merged[link + "/platform"]["sound-dai"]) == [handle("q6routing")], "routing")
        check(ints(merged[link + "/codec"]["sound-dai"]) == [handle(codec)], "codec")
        check(ints(cpu["dai-tdm-slot-num"]) == [2] and
              ints(cpu["dai-tdm-slot-width"]) == [32], "slot request")
    pin_handles = ints(merged[sym("domino_mics")]["pinctrl-0"])
    check(pin_handles == [handle("domino_pri"), handle("domino_delegate")], "pin state")
    for domain, label, sub, function, pins in (
        ("tlmm", "domino_delegate", "", "egpio", [98, 99, 100, 101]),
        ("lpass_tlmm", "domino_pri", "/sck-pins", "i2s1_clk", [6]),
        ("lpass_tlmm", "domino_pri", "/ws-pins", "i2s1_ws", [7]),
        ("lpass_tlmm", "domino_pri", "/data-pins", "i2s1_data", [8, 9])):
        pin_path = sym(label) + sub
        check(pin_path.startswith(sym(domain) + "/"), "pin domain")
        state = merged[pin_path]
        check(state["function"] == f'"{function}"' and
              re.findall(r'gpio(\d+)', state["pins"]) == list(map(str, pins)), "pin mux")
        for prior, fields in before.items():
            if prior.startswith(sym(domain) + "/") and "pins" in fields:
                if any(int(n) in pins for n in re.findall(r'gpio(\d+)', fields["pins"])):
                    key = sym(domain) + "/" + prior[len(sym(domain)) + 1:].split("/")[0]
                    for name in (key, prior):
                        if "phandle" in before[name]:
                            ref = ints(before[name]["phandle"])[0]
                            for props in before.values():
                                for k, v in props.items():
                                    if re.fullmatch("pinctrl-[0-9]+", k):
                                        check(ref not in ints(v), f"existing pin owner {name}")
    print(f"{before_path.name} PASS retained {len(before)} nodes, primary 16/SD0 + 17/SD1, 2x32 requested")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("serial")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = args.output.expanduser().resolve()
    check(out.is_relative_to(Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve()), "use a new directory under ~/.domino")
    out.mkdir(parents=True, exist_ok=False)
    def snapshot(name, cmd):
        path = out/name
        data = run("adb", "-s", args.serial, "exec-out", cmd)
        check(data[:4] == bytes.fromhex("d00dfeed"), "invalid FDT " + name)
        path.write_bytes(data)
        print(name, hashlib.sha256(data).hexdigest())
        return path
    live = snapshot("live.dtb", "dtc -q -q -q -I fs -O dtb /proc/device-tree")
    panel = snapshot("screen.dtbo", "cat " + VENDOR + "panel-5in_touch_a-dsi.dtbo")
    overlay = out/"domino.dtbo"
    run("dtc", "-@", "-I", "dts", "-O", "dtb", "-o", overlay, SOURCE)
    bases = [live]
    for lanes in (2, 4):
        stock = snapshot(f"{lanes}.dtb", f"cat {VENDOR}full-{lanes}lanes.dtb")
        screen = out/f"5in-{lanes}.dtb"
        run("fdtoverlay", "-i", stock, "-o", screen, panel)
        check(b"waveshare,5.0-dsi-touch-a" in screen.read_bytes(), "missing panel")
        bases.append(screen)
    for base in bases:
        candidate = out/("merged-" + base.name)
        run("fdtoverlay", "-i", base, "-o", candidate, overlay)
        verify(base, candidate)
    fault = out/"crossed.dtb"
    fault.write_bytes((out/"merged-live.dtb").read_bytes())
    dai = properties(live)["/__symbols__"]["q6afedai"].strip('"')
    run("fdtput", "-t", "i", fault, dai + "/dai@11", "qcom,sd-lines", "0")
    try:
        verify(live, fault)
    except ValueError as error:
        check(str(error) == "wrong data line", str(error))
    else:
        raise ValueError("accepted crossed data")
    print("Rejected shared SD0 negative control. Structural check only. No device writes.")


if __name__ == "__main__":
    main()
