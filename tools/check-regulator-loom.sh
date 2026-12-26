#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
: "${DOMINO_CHECK_DIR:?Set a private report directory}"
export DOMINO_CHECK_DIR=$(mktemp -d "$DOMINO_CHECK_DIR/regulator.XXXXXXXX")
bash tools/check-drive-loom.sh
kicad-cli sch export netlist --format kicadxml -o "$DOMINO_CHECK_DIR/assembly.xml" electronics/DominoP4/DominoP4.kicad_sch
"${FREECAD_CMD:-freecadcmd}" tools/check-regulator-loom.FCMacro >"$DOMINO_CHECK_DIR/regulator.log" 2>&1
grep -E 'J50[23]|PASS regulator|rejected=|Exception' "$DOMINO_CHECK_DIR/regulator.log"
grep -q 'PASS regulator connector readback' "$DOMINO_CHECK_DIR/regulator.log"
# Repeat the endpoint checks on the assembled revision. An inventory alone
# cannot establish completion. Set P4_REQUIRE_COMPLETE=1 for release checks.
export P4_INSTALLED=1
for kind in drive regulator; do
    log="$DOMINO_CHECK_DIR/installed-$kind.log"
    "${FREECAD_CMD:-freecadcmd}" "tools/check-$kind-loom.FCMacro" >"$log" 2>&1
    grep -E 'connector|contacts_checked|terminal inventory|Exception|rejected=' "$log"
    if [ "$kind" = drive ]; then
        grep -q 'Completed installed terminal inventory' "$log"
    else
        grep -q 'PASS regulator connector readback' "$log"
    fi
done
log="$DOMINO_CHECK_DIR/power-variants.log"
"${FREECAD_CMD:-freecadcmd}" tools/check-power-variants.FCMacro >"$log" 2>&1
grep -E 'boards=|power connector|DONE|Exception' "$log"
grep -q 'DONE power variant inspection' "$log"
log="$DOMINO_CHECK_DIR/amplifier.log"
"${FREECAD_CMD:-freecadcmd}" tools/check-amplifier.FCMacro >"$log" 2>&1
grep -E 'J505|anchor|seated|draw_steps|Exception' "$log"
grep -q 'PASS J505 J205 rigid draw only' "$log"
