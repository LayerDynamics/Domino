#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
: "${CONTROL_OUT:?Set CONTROL_OUT to an external build directory}"
mkdir -p "$CONTROL_OUT"
out=$(cd "$CONTROL_OUT" && pwd -P)
case "$out/" in "$PWD/"*) echo 'Use an external CONTROL_OUT' >&2; exit 2;; esac
for program in p4 control_usb control_service control_waveform; do
    "${CXX:-c++}" -std=c++14 -Wall -Wextra -Werror -I. -Isimulation/control-stubs \
        "simulation/$program.cpp" -o "$out/$program"
    "$out/$program"
done
