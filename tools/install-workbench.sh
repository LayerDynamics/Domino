#!/bin/bash
# User-local UNO Q install. No package, service, model or profile changes.
set -euo pipefail
cd "$(dirname "$0")/.."
die() { echo "$*" >&2; exit 1; }
bins=(domino-workbench domino-standalone domino-link)
target=aarch64-unknown-linux-musl
export CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-"$PWD/target"}
build() {
    CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld \
        cargo build --locked --release --target "$target" \
        --bin domino-workbench --bin domino-standalone --bin domino-link
    cd "$CARGO_TARGET_DIR/$target/release"
    for bin in "${bins[@]}"; do
        file "$bin" | grep -E 'ELF 64-bit.*aarch64.*statically linked' || die "Unexpected executable $bin"
    done
}
if [[ $# == 1 && $1 == --build-only ]]; then build; exit; fi
[[ $# == 3 && $1 == --serial && $2 =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ && ( $3 == --check || $3 == --install ) ]] ||
    die 'Usage: tools/install-workbench.sh --build-only | --serial SERIAL (--check | --install)'
serial=$2
remote() { adb -s "$serial" shell -T "$@"; }
[[ $(adb -s "$serial" get-state) == device ]] || die 'Selected ADB device unavailable'
remote 'sh -se' <<'CHECK'
test "$(id -un)" = arduino && test "$HOME" = /home/arduino && test "$(uname -m)" = aarch64 ||
    { echo "Expected UNO Q arduino account on ARM64" >&2; exit 1; }
cd "$HOME"
test -d domino && test ! -L domino && test -x domino/domino-app ||
    { echo "Missing ~/domino directory or executable domino-app manager" >&2; exit 1; }
command -v sha256sum
command -v python3
models="$HOME/domino/llama-b13661"
if test -s "$models/smol.gguf" && test -r "$models/smol.gguf" && test -x "$models/llama-completion"; then
    echo "Local model and runner found in $models (inference untested)"
else
    echo "No complete local llama-b13661 installation found. Notebook remains available."
fi
test ! -L domino/bin || { echo "Refusing symlink ~/domino/bin" >&2; exit 1; }
if test -e domino/bin; then
    cd domino/bin
    for b in domino-workbench domino-standalone domino-link; do
        if test -e "$b" || test -L "$b"; then
            test "$(readlink "$b")" = ".workbench-live/$b" ||
                { echo "Refusing to replace unmanaged $b" >&2; exit 1; }
        fi
    done
    if test -e .workbench-live || test -L .workbench-live; then
        readlink .workbench-live | grep -Ex '[.]workbench-[a-zA-Z0-9]{10}' ||
            { echo "Refusing unmanaged .workbench-live" >&2; exit 1; }
    fi
fi
echo "UNO Q workbench preflight passed"
CHECK
[[ $3 == --install ]] || exit 0
build
stage=$(remote 'umask 077; cd "$HOME/domino" && mkdir -p bin && cd bin && mktemp -d .workbench-XXXXXXXXXX')
[[ $stage =~ ^\.workbench-[a-zA-Z0-9]{10}$ ]] || die 'Invalid staging directory'
echo "Staging $stage"
for bin in "${bins[@]}"; do
    remote "umask 077; cat > /home/arduino/domino/bin/$stage/$bin" < "$bin"
done
shasum -a 256 "${bins[@]}" | remote "cd /home/arduino/domino/bin/$stage && sha256sum -c -"
remote "sh -se -- $stage" <<'ACTIVATE'
umask 077
cd "$HOME/domino/bin/$1"
chmod 700 domino-workbench domino-standalone domino-link
./domino-workbench --help >/dev/null
./domino-standalone --help >/dev/null
cd ..
if test -L .workbench-live; then echo "Previous release $(readlink .workbench-live)"; fi
for b in domino-workbench domino-standalone domino-link; do
    if test ! -L "$b"; then ln -s ".workbench-live/$b" "$b"; fi
    test "$(readlink "$b")" = ".workbench-live/$b"
done
ln -s "$1" "$1/new-live"
mv -Tf "$1/new-live" .workbench-live
test "$(readlink .workbench-live)" = "$1"
./domino-workbench --help
echo "Installed $1 in $HOME/domino/bin"
ACTIVATE
