#!/bin/bash
# Compile only. No upload, flash, or serial operations.
set -eu
cd "$(dirname "$0")/../../.."
: "${CONTROL_OUT:?Set CONTROL_OUT to an absolute path outside the checkout}"
mkdir -p "$CONTROL_OUT"
out=$(cd "$CONTROL_OUT" && pwd -P)
case "$out/" in "$PWD/"*) echo 'Use an external CONTROL_OUT' >&2; exit 2;; esac
export ARDUINO_BUILD_CACHE_PATH="$out/cache"
compile_image() {
    arduino-cli compile --jobs 3 --fqbn "$2" --build-path "$out/$1" \
      --build-property "compiler.cpp.extra_flags=-I$PWD" \
      "firmware/boards/domino-control/$1"
    test -s "$out/$1/$1.ino.$3"
}
case "${1:-both}" in
  waveform) compile_image waveform rp2040:rp2040:rpipico2 uf2; exit 0 ;;
  service|motion|both) ;;
  *) echo "Expected service, motion, waveform or both" >&2; exit 2 ;;
esac
if [ "${1:-both}" != motion ]; then
    compile_image service esp32:esp32:esp32c6:CDCOnBoot=cdc bin
fi
if [ "${1:-both}" != service ]; then
    compile_image motion rp2040:rp2040:rpipico2 uf2
fi
if [ "${1:-both}" = both ]; then
    shasum -a 256 "$out"/{service/service.ino.bin,motion/motion.ino.uf2}
    echo "Control-boards images=2"
fi
