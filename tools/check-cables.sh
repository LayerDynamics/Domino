#!/bin/bash
# Inventory only. A successful run does not certify installed cable fit.
set -eu
cd "$(dirname "$0")/.."
: "${DOMINO_CHECK_DIR:?Set a private report directory}"
DOMINO_CHECK_DIR=$(mktemp -d "$DOMINO_CHECK_DIR/cables.XXXXXXXX")
export DOMINO_CHECK_DIR
echo "$DOMINO_CHECK_DIR"
bash tools/check-regulator-loom.sh
set -- "$DOMINO_CHECK_DIR"/regulator.*
[ "$#" = 1 ] && [ -d "$1" ] || exit 1
DOMINO_CHECK_DIR=$1
for kind in uno display touch camera audio sensors; do
    log="$DOMINO_CHECK_DIR/$kind.log"
    "${FREECAD_CMD:-freecadcmd}" "tools/check-$kind.FCMacro" >"$log" 2>&1
    grep -E 'KiCad|DONE|Exception|connector|gap_mm|lower_bound|overlap|lead_lengths' "$log"
    grep -q "DONE $kind " "$log"
done
python3 -B - <<'PY'
import csv, hashlib, pathlib
root = pathlib.Path('mechanical/stock/P4-harness')
with (root/'sources.csv').open(newline='') as src:
    rows = list(csv.DictReader(src))
if not rows or {p.name for p in root.glob('*.step')} != {r['file'] for r in rows}:
    raise SystemExit('STEP inventory mismatch')
for r in rows:
    if hashlib.sha256((root/r['file']).read_bytes()).hexdigest() != r['sha256']:
        raise SystemExit('STEP mismatch '+r['file'])
    print(r['file'], r['status'])
print('Inventory only. STEP hashes checked=',len(rows))
PY
