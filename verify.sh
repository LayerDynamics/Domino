#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${CARGO_TARGET_DIR:?Set a build output directory outside the source tree}"
mkdir -p "$CARGO_TARGET_DIR"
export DOMINO_TRACE="$CARGO_TARGET_DIR/reference.json"
python3 -B tests/reference/reference_trace.py > "$DOMINO_TRACE"
cargo test --locked -- --include-ignored
python3 -B -m unittest discover -s tests/reference
out="$CARGO_TARGET_DIR"
cc -std=c11 -Wall -Wextra -Werror -c platform/communication/heartbeat.c -o "$out/link.o"
cc -std=c11 -Wall -Wextra -Werror tests/control.c firmware/domino-rt/service.c "$out/link.o" -o "$out/control"
"$out/control"
for test in trajectory test_ambient; do
    c++ -std=c++14 -Wall -Wextra -Werror "tests/$test.cpp" "$out/link.o" -o "$out/$test"
    "$out/$test"
done
tools/build-head.sh "$out/head-tests"
cargo build --locked --bin domino-sizing
"$out/debug/domino-sizing" 1.1 150 .5 1.47 8 20
for sample in '1.1 150 .104 1.47 8 20' '1.1 150 .5 1.47 5 20' '1.1 150 .5 1.47 8 50'; do
    if "$out/debug/domino-sizing" $sample; then exit 1; else test "$?" = 2; fi
done
cargo build --locked --bin domino-link
python3 -B tests/control-link.py "$out/debug/domino-link"
CONTROL_OUT="$out/control-sim" bash simulation/verify-control.sh
