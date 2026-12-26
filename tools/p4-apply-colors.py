#!/usr/bin/env python3
"""Inject canonical Domino P4 viewport colors & camera into any headless freecadcmd .FCStd archive.

Headless `freecadcmd` builds write Document.xml + .brp geometry without GuiDocument.xml,
so FreeCAD GUI opens them in default flat gray. This script runs automatically after
`freecadcmd` finishes (< 0.2 s), reads Document.xml (object types, Visibility, Finish),
applies authentic per-component colors to 100% of Part::Feature objects (failing loudly
in --strict mode if any new part is unmapped), and atomically writes GuiDocument.xml +
FreeCAD 26.3 ShapeAppearance (v3) material entries without touching any B-Rep geometry.

Usage:
  python3 tools/p4-apply-colors.py [--strict] <path/to/model.FCStd>
"""
from __future__ import annotations

import os
import shutil
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

DEFAULT_MATERIAL_UUID = b"7f9fd73b-50c9-41d8-b7b2-575a030c1eeb"

# Canonical Domino P4 RGB palette (0..1 floats)
SAND = (0.85, 0.81, 0.72)
SAND_MOD = (0.82, 0.78, 0.69)
CLAY = (0.76, 0.69, 0.59)
SLATE = (0.24, 0.27, 0.30)
CHARCOAL = (0.22, 0.21, 0.21)
BLACK = (0.14, 0.14, 0.15)
ADAFRUIT_BLACK = (0.12, 0.13, 0.15)
GRAPHITE = (0.34, 0.36, 0.39)
STEEL = (0.74, 0.76, 0.80)
COPPER = (0.82, 0.52, 0.26)
KAPTON = (0.84, 0.50, 0.18)
ORANGE = (0.91, 0.43, 0.14)
PCB_GREEN = (0.12, 0.48, 0.24)
ARDUINO_TEAL = (0.00, 0.53, 0.57)
GLASS = (0.16, 0.22, 0.28)
JST_WHITE = (0.92, 0.91, 0.87)
HDMI_ORANGE = (0.98, 0.49, 0.08)
TOUCH_CYAN = (0.08, 0.66, 0.96)
AUDIO_VIOLET = (0.58, 0.34, 0.78)
I2S_TEAL = (0.16, 0.64, 0.66)
UART_GREEN = (0.20, 0.70, 0.36)
CTRL_BLUE = (0.26, 0.52, 0.76)
BLUE_WIRE = (0.18, 0.46, 0.82)
RED_WIRE = (0.82, 0.16, 0.14)
YELLOW_WIRE = (0.92, 0.76, 0.12)
SPEAKER_RED = (0.76, 0.22, 0.18)
BRACKET_BLUEGRAY = (0.32, 0.36, 0.42)
HUB_NAVY = (0.18, 0.22, 0.28)
FUSE_4A_PINK = (0.90, 0.45, 0.60)
FUSE_75A_BROWN = (0.55, 0.32, 0.16)
FUSE_2A_GRAY = (0.62, 0.64, 0.66)
FUSE_AMBER = (0.90, 0.65, 0.12)
DISPLAY_SLATE = (0.34, 0.43, 0.50)

FINISH_MAP: dict[str, tuple[tuple[float, float, float], int]] = {
    "sand": (SAND, 0),
    "clay": (CLAY, 0),
    "graphite": (GRAPHITE, 0),
    "orange": (ORANGE, 0),
    "black": (BLACK, 0),
    "metal": (STEEL, 0),
    "pcb": (PCB_GREEN, 0),
    "glass": (GLASS, 65),
}

# Exact per-object color overrides
EXACT_COLORS: dict[str, tuple[tuple[float, float, float], int]] = {
    # Outer Shell (15 pcs + bolts)
    "ShellFrontCowl": (SAND, 0),
    "ShellLeftSide": (SAND, 0),
    "ShellRightSide": (SAND, 0),
    "ShellRearPanel": (SAND, 0),
    "ShellTopDeckLeft": (SAND_MOD, 0),
    "ShellTopDeckRight": (SAND_MOD, 0),
    "ShellTopGpioHatch": (SAND, 0),
    "ShellLeftDebugBezel": (SLATE, 0),
    "ShellLeftDebugDoor": (SAND_MOD, 0),
    "ShellLeftVentCartridge": (SAND_MOD, 0),
    "ShellRightGpioBezel": (SLATE, 0),
    "ShellRightGpioDoor": (SAND_MOD, 0),
    "ShellRightIOPanel": (SAND_MOD, 0),
    "ShellRearPowerBezel": (SLATE, 0),
    "ShellRearCutDoor": (SAND_MOD, 0),
    "ShellRearGuard": (SAND_MOD, 0),
    "ShellRearGuardM3": (STEEL, 0),
    "K1": (BRACKET_BLUEGRAY, 0),
    "K601": (BRACKET_BLUEGRAY, 0),
    "ShellM3": (STEEL, 0),
    # Modular Base
    "BasePlateCenter": (SLATE, 0),
    "BasePlateLeft": (SLATE, 0),
    "BasePlateRight": (SLATE, 0),
    "BaseSpliceL": (CHARCOAL, 0),
    "BaseSpliceR": (CHARCOAL, 0),
    "LeftRail": (SLATE, 0),
    "RightRail": (SLATE, 0),
    "RearBridge": (SLATE, 0),
    "LeftBayTray": (GRAPHITE, 0),
    "RightBayTray": (GRAPHITE, 0),
    "CutLoopMount": (GRAPHITE, 0),
    "PowerJackBlock": (CHARCOAL, 0),
    "BaseJointM3": (STEEL, 0),
    # Head Packaging & Media
    "SpeakerCradleL": (BRACKET_BLUEGRAY, 0),
    "SpeakerCradleR": (BRACKET_BLUEGRAY, 0),
    "AmplifierMount": (BRACKET_BLUEGRAY, 0),
    "MicBracketL": (BRACKET_BLUEGRAY, 0),
    "MicBracketR": (BRACKET_BLUEGRAY, 0),
    "HeadHubMount": (BRACKET_BLUEGRAY, 0),
    "HeadHubEnvelope": (HUB_NAVY, 0),
    "HubHostLead": (CHARCOAL, 0),
    "HubHostBoot": (HUB_NAVY, 0),
    **{"Head12Supply"+s: (RED_WIRE, 0) for s in ("Base", "", "Tail")},
    **{"Head12Return"+s: (BLACK, 0) for s in ("Base", "", "Tail")},
    "HeadHDMILead": (HDMI_ORANGE, 0),
    "HeadTouchLead": (TOUCH_CYAN, 0),
    "HeadAudioUSBLead": (AUDIO_VIOLET, 0),
    # HeadWiring, FrontPanel & MotorWiring (complete wiring macro)
    **{f"FP01Screw{i}": (STEEL, 0) for i in range(1,5)},
    "FrontPanelPCB": (PCB_GREEN, 0),
    "FrontPanelBracket": (BRACKET_BLUEGRAY, 0),
    "FrontBtnLLead": (CTRL_BLUE, 0),
    "FrontBtnRLead": (CTRL_BLUE, 0),
    "FrontRotaryLead": (CTRL_BLUE, 0),
    "FrontPanelI2CLead": (I2S_TEAL, 0),
    "MotorLeadM1Front": (YELLOW_WIRE, 0),
    "MotorLeadM2Rear": (YELLOW_WIRE, 0),
    "MotorLeadM3Yaw": (YELLOW_WIRE, 0),
    "HeadI2SLead": (I2S_TEAL, 0),
    "HeadMicLLead": (I2S_TEAL, 0),
    "HeadMicRLead": (I2S_TEAL, 0),
    "HeadAmpFeedLead": (AUDIO_VIOLET, 0),
    "HeadHostUSBCLead": (CHARCOAL, 0),
    "HeadI2SAmpLead": (I2S_TEAL, 0),
    "HeadI2SMicLLead": (I2S_TEAL, 0),
    "HeadI2SMicRLead": (I2S_TEAL, 0),
    "HeadSpeakerLLead": (SPEAKER_RED, 0),
    "HeadSpeakerRLead": (SPEAKER_RED, 0),
    "HeadUARTLead": (UART_GREEN, 0),
    "FrontButtonsLead": (CTRL_BLUE, 0),
    "ServoFrontLead": (YELLOW_WIRE, 0),
    "ServoRearLead": (YELLOW_WIRE, 0),
    "BaseUARTLead": (UART_GREEN, 0),
    # Head & Front Controls
    "Bonnet": (SAND, 0),
    "Surround": (SAND, 0),
    "Fascia": (CHARCOAL, 0),
    "Dial": (ORANGE, 0),
    "PianoKey": (GRAPHITE, 0),
    "PianoKey001": (GRAPHITE, 0),
    "KeyCarrier": (SLATE, 0),
    "CameraPlate": (CHARCOAL, 0),
    "CameraRetainer0": (SLATE, 0),
    "CameraRetainer1": (SLATE, 0),
    "EncoderMounts": (SLATE, 0),
    "CSIFlexLoop": (KAPTON, 0),
    "J1SFW": (JST_WHITE, 0),
    "J1Pads": (COPPER, 0),
    "B3Pads": (COPPER, 0),
    "J1Support": (BLUE_WIRE, 0),
    "B3Support": (BLUE_WIRE, 0),
    "J1Tail": (KAPTON, 0),
    "B3Tail": (KAPTON, 0),
    "PortBridge": (SLATE, 0),
    # PCBs: Custom Domino Green, Arduino Teal, Adafruit Matte Black
    "Backplane": (PCB_GREEN, 0),
    "RoboticsCarrier": (PCB_GREEN, 0),
    "Socket": (PCB_GREEN, 0),
    "ControlModule": (PCB_GREEN, 0),
    "CutLoop": (PCB_GREEN, 0),
    "PowerBoard": (PCB_GREEN, 0),
    "TorsoBoard": (PCB_GREEN, 0),
    "HeadBoard": (PCB_GREEN, 0),
    "D24V90F5": (PCB_GREEN, 0),
    "Camera": (PCB_GREEN, 0),
    "UNO": (ARDUINO_TEAL, 0),
    "ASX00083": (ARDUINO_TEAL, 0),
    "ToF": (ADAFRUIT_BLACK, 0),
    "Light": (ADAFRUIT_BLACK, 0),
    "MicL": (ADAFRUIT_BLACK, 0),
    "MicR": (ADAFRUIT_BLACK, 0),
    "Amplifier": (ADAFRUIT_BLACK, 0),
    "Rotary": (ADAFRUIT_BLACK, 0),
    "MCHStreamerLiteEnvelope": (HUB_NAVY, 0),
    # Seated Connectors & Reference Envelopes
    "HDMISeated": (HDMI_ORANGE, 0),
    "DisplaySeated": (DISPLAY_SLATE, 0),
    "TouchSeated": (TOUCH_CYAN, 0),
    "USBElbowAllowance": (TOUCH_CYAN, 50),
    "HDMIElbowAllowance": (HDMI_ORANGE, 50),
    "ControlEnvelopes": (SLATE, 35),
    # Fuses
    "MiniFuse": (FUSE_4A_PINK, 0),
    "MiniFuse001": (FUSE_75A_BROWN, 0),
    "MiniFuse002": (FUSE_2A_GRAY, 0),
    "F601": (FUSE_AMBER, 0),
    "FuseEnvelope": (FUSE_AMBER, 40),
    # Regulator, Input & Amplifier Power Harnesses
    "InputLead1": (RED_WIRE, 0),
    "InputLead2": (BLACK, 0),
    "VinLead": (RED_WIRE, 0),
    "VinReturn": (BLACK, 0),
    "VoutLead": (RED_WIRE, 0),
    "VoutReturn": (BLACK, 0),
    "AmpWire1": (RED_WIRE, 0),
    "AmpWire2": (BLACK, 0),
    "PHR2": (JST_WHITE, 0),
    "AmpBaseCap": (ORANGE, 0),
    "AmpHeadCap": (ORANGE, 0),
    "LinkTPUComb": (ORANGE, 0),
    "LinkGround": (BLACK, 0),
    "LinkV33": (RED_WIRE, 0),
    "LinkData": (BLUE_WIRE, 0),
    "LinkClock": (YELLOW_WIRE, 0),
    "QwiicGround": (BLACK, 0),
    "QwiicV33": (RED_WIRE, 0),
    "QwiicData": (BLUE_WIRE, 0),
    "QwiicClock": (YELLOW_WIRE, 0),
    # Fasteners & Mounting Hardware
    "CutMounts": (STEEL, 0),
    "RearKeepers": (STEEL, 0),
    "SocketScrews": (STEEL, 0),
    "CarrierScrews": (STEEL, 0),
    "RoofM3": (STEEL, 0),
    "RoofM001": (STEEL, 0),
    "J413Washer": (STEEL, 0),
    "J413Nut": (STEEL, 0),
}

ISO_CAMERA = (
    "OrthographicCamera {\n"
    "  viewportMapping ADJUST_CAMERA\n"
    "  position 240 -260 290\n"
    "  orientation 0.72 0.27 0.25 1.15\n"
    "  nearDistance 0\n"
    "  farDistance 900\n"
    "  aspectRatio 1\n"
    "  focalDistance 420\n"
    "  height 360\n"
    "\n}\n"
)


def pack_rgba(rgb: tuple[float, float, float]) -> int:
    r = max(0, min(255, int(round(rgb[0] * 255))))
    g = max(0, min(255, int(round(rgb[1] * 255))))
    b = max(0, min(255, int(round(rgb[2] * 255))))
    return (r << 24) | (g << 16) | (b << 8) | 0xFF


def make_shape_appearance_bytes(rgb: tuple[float, float, float], transparency_pct: int = 0) -> bytes:
    """Build FreeCAD 26.3 MaterialList v3 binary entry (76 bytes)."""
    ambient = 0x555555FF
    diffuse = pack_rgba(rgb)
    specular = 0x888888FF
    emissive = 0x000000FF
    shininess = 0.85
    trans = max(0.0, min(1.0, transparency_pct / 100.0))
    return struct.pack(
        "<I4I4fI36s",
        1,
        ambient,
        diffuse,
        specular,
        emissive,
        shininess,
        trans,
        0.0,
        0.0,
        len(DEFAULT_MATERIAL_UUID),
        DEFAULT_MATERIAL_UUID,
    )


def pick_color(name: str, finish: str) -> tuple[tuple[float, float, float], int, bool]:
    """Return (rgb, transparency_pct, matched_explicitly)."""
    if name in EXACT_COLORS:
        rgb, t = EXACT_COLORS[name]
        return rgb, t, True
    if finish and finish in FINISH_MAP:
        rgb, t = FINISH_MAP[finish]
        return rgb, t, True
    if name.startswith("Plug"):
        return CHARCOAL, 0, True
    if name.startswith("ActuatorStrip"):
        return GRAPHITE, 0, True
    if name.startswith("ControlStrip"):
        return BLUE_WIRE, 0, True
    if name in ("LinkFeed0", "LinkSupply0", "LinkMotor0"):
        return RED_WIRE, 0, True
    if name in ("LinkFeed1", "LinkSupply1", "LinkMotor1"):
        return BLACK, 0, True
    if name.startswith("LinkLoop"):
        return ORANGE, 0, True
    if name.startswith("LinkServo"):
        return YELLOW_WIRE, 0, True
    if name.endswith("SHR04V"):
        return JST_WHITE, 0, True
    if name.endswith("Copper") or name.startswith(("BareEnd", "LugFillet", "PHCore", "MKCore")):
        return COPPER, 0, True
    if name.endswith("SSH003") or name.startswith("PHContact"):
        return STEEL, 0, True
    if any(k in name for k in ("Bolt", "Screw", "Pin", "Bearing", "Washer", "Fastener", "Nut")):
        return STEEL, 0, True
    return GRAPHITE, 0, False


def apply_colors(fcstd_path: Path, strict: bool = False) -> tuple[int, list[str]]:
    with zipfile.ZipFile(fcstd_path, "r") as zin:
        doc_xml = zin.read("Document.xml")
        existing_entries = [
            (info, zin.read(info.filename))
            for info in zin.infolist()
            if info.filename != "GuiDocument.xml" and not info.filename.startswith("ShapeAppearance")
        ]

    root = ET.fromstring(doc_xml)
    obj_types: dict[str, str] = {}
    for o in root.findall("./Objects/Object"):
        obj_types[o.attrib["name"]] = o.attrib.get("type", "")

    vp_chunks: list[str] = []
    sa_files: list[tuple[str, bytes]] = []
    unmapped: list[str] = []
    sa_idx = 0

    for o in root.findall("./ObjectData/Object"):
        name = o.attrib["name"]
        otype = obj_types.get(name, "")
        vis = True
        finish = ""
        for p in o.findall("./Properties/Property"):
            pname = p.attrib.get("name", "")
            if pname == "Visibility":
                b = p.find("Bool")
                if b is not None:
                    vis = b.attrib.get("value", "true") == "true"
            elif pname == "Finish":
                s = p.find("String")
                if s is not None:
                    finish = s.attrib.get("value", "")

        vis_str = "true" if vis else "false"
        if otype == "Part::Feature":
            rgb, transp, matched = pick_color(name, finish)
            if not matched:
                unmapped.append(name)
            sa_name = "ShapeAppearance" if sa_idx == 0 else f"ShapeAppearance{sa_idx}"
            sa_idx += 1
            sa_files.append((sa_name, make_shape_appearance_bytes(rgb, transp)))
            vp_chunks.append(
                f'        <ViewProvider name="{name}" expanded="0" treeRank="-1">\n'
                f'            <Properties Count="4" TransientCount="0">\n'
                f'                <Property name="LineWidth" type="App::PropertyFloatConstraint" status="1">\n'
                f'                    <Float value="1.0000000000000000"/>\n'
                f'                </Property>\n'
                f'                <Property name="ShapeAppearance" type="App::PropertyMaterialList" status="1">\n'
                f'                    <MaterialList file="{sa_name}" version="3"/>\n'
                f'                </Property>\n'
                f'                <Property name="Transparency" type="App::PropertyPercent" status="1">\n'
                f'                    <Integer value="{transp}"/>\n'
                f'                </Property>\n'
                f'                <Property name="Visibility" type="App::PropertyBool" status="1">\n'
                f'                    <Bool value="{vis_str}"/>\n'
                f'                </Property>\n'
                f'            </Properties>\n'
                f'        </ViewProvider>'
            )
        else:
            vp_chunks.append(
                f'        <ViewProvider name="{name}" expanded="0" treeRank="-1">\n'
                f'            <Properties Count="1" TransientCount="0">\n'
                f'                <Property name="Visibility" type="App::PropertyBool" status="1">\n'
                f'                    <Bool value="{vis_str}"/>\n'
                f'                </Property>\n'
                f'            </Properties>\n'
                f'        </ViewProvider>'
            )

    if strict and unmapped:
        raise SystemExit(f"FAIL unmapped Part::Feature colors ({len(unmapped)}): {unmapped}")

    cam_escaped = ISO_CAMERA.replace("\n", "&#10;")
    gui_xml = (
        "<?xml version='1.0' encoding='utf-8'?>\n"
        "<Document SchemaVersion=\"1\" HasExpansion=\"1\">\n"
        "    <Expand />\n"
        f"    <ViewProviderData Count=\"{len(vp_chunks)}\">\n"
        + "\n".join(vp_chunks)
        + "\n    </ViewProviderData>\n"
        f'    <Camera settings="{cam_escaped}"/>\n'
        "</Document>\n"
    ).encode("utf-8")

    fd, tmp_name = tempfile.mkstemp(suffix=".FCStd", dir=str(fcstd_path.parent))
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp_name, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for info, data in existing_entries:
                zout.writestr(info, data)
            zout.writestr("GuiDocument.xml", gui_xml)
            for fname, blob in sa_files:
                zout.writestr(fname, blob)
        shutil.move(tmp_name, str(fcstd_path))
    finally:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)

    return len(sa_files), unmapped


def main() -> None:
    args = sys.argv[1:]
    strict = False
    if "--strict" in args:
        strict = True
        args.remove("--strict")
    if len(args) != 1:
        raise SystemExit("Usage: python3 tools/p4-apply-colors.py [--strict] <model.FCStd>")
    target = Path(args[0])
    if not target.is_file():
        raise SystemExit(f"Not found: {target}")
    count, unmapped = apply_colors(target, strict=strict)
    print(f"PASS applied viewport colors to {target} (materials={count}, unmapped={len(unmapped)})")
    if unmapped:
        print("UNMAPPED:", unmapped)


if __name__ == "__main__":
    main()
