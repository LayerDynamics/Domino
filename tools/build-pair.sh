#!/bin/sh
set -eu
out="${CARGO_TARGET_DIR:?Set external build directory}/rv32"
mkdir -p "$out"
cc=${CLANG:-/opt/homebrew/opt/llvm/bin/clang}
host=$(rustc -vV | sed -n 's/^host: //p')
linker="$(rustc --print sysroot)/lib/rustlib/$host/bin/rust-lld"
for src in firmware/boards/domino-control/bench/service.c firmware/boards/domino-control/bench/user.cpp; do
 name=$(basename "$src")
 "$cc" --target=riscv32-unknown-elf -march=rv32i -mabi=ilp32 -ffreestanding -fno-exceptions -fno-unwind-tables -Os -c "$src" -o "$out/$name.o"
 "$linker" -flavor gnu -m elf32lriscv --oformat=binary --image-base=0 -Ttext=0 -e _start "$out/$name.o" -o "$out/$name.bin"
done
