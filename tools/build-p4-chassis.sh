#!/usr/bin/env bash
# Rebuild the populated boards in a private copy of the current chassis.
# Keep the mechanical features and harnesses from the single canonical revision.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONOPTIMIZE=0 PYTHONDONTWRITEBYTECODE=1 P4_BATCH=1
FC=${FREECAD_BIN_DIR:-/Applications/FreeCAD-26.3RC1.app/Contents/Resources/bin}
mkdir -p "${DOMINO_HOME:-$HOME/.domino}"
stage=$(mktemp -d "${DOMINO_HOME:-$HOME/.domino}/open-chassis.XXXXXXXX")
echo "Staging in $stage"
export P4_OUT="$stage" FREECAD_USER_HOME="$stage/home"
export TMPDIR="$stage/tmp/"
mkdir -p "$FREECAD_USER_HOME" "$TMPDIR"

# Missing, stale, unmatched or duplicate boards block the build before staging.
python3 -B tools/p4-board-inventory.py "$stage/installed" > "$stage/inventory.log" 2>&1
grep -q '^PASS P4 installed PCB inventory 13 ' "$stage/inventory.log"
"$FC/freecadcmd" "$PWD/tools/p4-head-packaging.FCMacro" > "$stage/rebuild.log" 2>&1
test -s "$stage/open.FCStd"
test -s "$stage/closed.FCStd"
python3 -B - "$stage" <<'PY'
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import runpy
import sys

sys.path.insert(0, 'tools')
import p4
import p4_verify

stage = Path(sys.argv[1])
p4.MODEL = stage/'closed.FCStd'
p4.HOME = stage/'validation'
inputs = json.loads((stage/'installed/inputs.json').read_text())
revision = inputs['mechanical/domino-p4-electronics.FCStd']
errors = []
p4_verify._inspect(stage/'inventory.log', [f'PASS P4 installed PCB inventory 13 {revision}'], errors)
p4_verify._inspect(stage/'rebuild.log', [f'PASS reopened current chassis {revision}'], errors)
if errors:
    raise SystemExit(errors)
before = {path: p4.digest(path) for path in (p4.MODEL, stage/'open.FCStd')}
checks = ('motion', 'installation', 'static', 'layout', 'service', 'prints', 'cables')
with ThreadPoolExecutor(max_workers=4) as workers:
    jobs = {name: workers.submit(p4.check, name, True) for name in checks}
    failed = [name for name, job in jobs.items() if job.result() or p4.state(name) != 'passed']
if failed:
    raise SystemExit(f'Failed checks on the rebuilt closed chassis {failed}')
if any(p4.digest(path) != digest for path, digest in before.items()):
    raise SystemExit('Staged model changed during checks')
if runpy.run_path('tools/p4-board-inventory.py')['sources']() != inputs:
    raise SystemExit('Inputs changed during chassis verification')
print('Verified staged open and closed chassis. Full checks ran with shell installed.', stage)
PY
