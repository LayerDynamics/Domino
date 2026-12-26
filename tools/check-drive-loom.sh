#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
: "${DOMINO_CHECK_DIR:?Set to a private report directory}"
bash electronics/DominoP4/check_connectors.sh
for b in Power Torso; do
 kicad-cli pcb export pos --format csv --units mm -o "$DOMINO_CHECK_DIR/$b-pos.csv" "electronics/DominoP4/$b/$b.kicad_pcb"
done
"${FREECAD_CMD:-freecadcmd}" tools/check-drive-loom.FCMacro >"$DOMINO_CHECK_DIR/drive-check.log" 2>&1
grep -E 'DrivePositive|DriveReturn|PASS KiCad' "$DOMINO_CHECK_DIR/drive-check.log"
grep -q 'PASS KiCad drive connector' "$DOMINO_CHECK_DIR/drive-check.log"
