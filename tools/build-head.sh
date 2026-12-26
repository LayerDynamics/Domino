#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
out=${1:?Pass an external build directory}
mkdir -p "$out"
cc -std=c11 -Wall -Wextra -Werror -c firmware/motion/head_limits.c -o "$out/head_limits.o"
for src in tools/head-path.cpp tests/head.cpp; do
  c++ -std=c++17 -Wall -Wextra -Werror "$src" "$out/head_limits.o" -o "$out/$(basename "$src" .cpp)"
done
"$out/head"
"$out/head-path" 0 3 7 0 0 4 6 5
if "$out/head-path" 0 0 0 0 38 1 0 0; then exit 1; else test "$?" = 2; fi
