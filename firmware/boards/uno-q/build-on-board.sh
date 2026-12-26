#!/bin/bash
# Invoke on the Domino UNO Q with the Arduino App Lab libraries installed.
set -eu
test "$(hostname)" = domino
cd ~/.arduino15/internal
libs=()
for dir in Arduino_RouterBridge_* Arduino_RPClite_* MsgPack_* ArxContainer_* ArxTypeTraits_* DebugLog_*; do
    test -d "$dir"
    libs+=(--libraries "$PWD/$dir")
done
arduino-cli compile -j 2 --fqbn arduino:zephyr:unoq:wait_linux_boot=yes \
    "${libs[@]}" --build-path "$HOME/domino/build" "$HOME/domino/sketch"
