#!/bin/sh
# This script runs over a fixed ADB channel. Only stdin contains conversation text.
set -eu
test "$(hostname)" = domino
cd "$HOME/domino/llama-b13661"
test -r smol.gguf && test -x llama-completion || exit 1
umask 077
input=$(mktemp /dev/shm/domino.XXXXXXXX)
trap 'rm -f "$input"' EXIT
cat >"$input"
export LD_LIBRARY_PATH="$PWD"
timeout -k 1 20 nice -n 10 ./llama-completion -m smol.gguf --device none -ngl 0 -t THREADS -c CONTEXT -n 64 -no-cnv --temp 0 --no-display-prompt --no-warmup -f "$input"
