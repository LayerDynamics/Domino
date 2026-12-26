#!/bin/bash
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d "${DOMINO_CHECK_DIR:?Set DOMINO_CHECK_DIR to a private report directory}/connectors.XXXXXXXX")
kicad-cli sch erc --exit-code-violations -o "$work/system.erc" DominoP4.kicad_sch
kicad-cli sch export netlist --format kicadxml -o "$work/system.xml" DominoP4.kicad_sch
python3 -B verify.py "$work/system.xml"
python3 -B Power/verify_power.py "$work/system.xml"
kicad-cli sch erc --exit-code-violations -o "$work/Power.erc" Power/Power.kicad_sch
kicad-cli sch export netlist --format kicadxml -o "$work/Power.xml" Power/Power.kicad_sch
python3 -B Power/check_sheet.py "$work/Power.xml"
for board in Torso Head Power; do
    source="$board/$board"
    if [ "$board" = Head ]; then
        source=Head/OptionA/HeadAKeyed
    fi
    if [ "$board" != Power ]; then
        kicad-cli sch export netlist --format kicadxml -o "$work/$board.xml" "$source.kicad_sch"
    fi
    kicad-cli pcb drc --schematic-parity --exit-code-violations -o "$work/$board.drc" "$source.kicad_pcb"
done
python3 -B check_hierarchy.py "$work"
kicad-cli sch export netlist --format kicadxml -o "$work/RoboticsCarrier.xml" ../RoboticsCarrier/RoboticsCarrier.kicad_sch
python3 -B Power/CutLoop/check.py "$work"
for board in Motor51 Startup51; do
    kicad-cli sch export netlist --format kicadxml -o "$work/$board.xml" "Power/$board/$board.kicad_sch"
done
python3 -B Power/check_rc03.py "$work"
