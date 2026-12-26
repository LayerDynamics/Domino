#!/bin/sh
# Use the board-resident service by default. Never silently switch profiles.
set -eu
cd "$(dirname "$0")/.."
export DOMINO_TARGET=${DOMINO_TARGET:-uno-q}
export DOMINO_MODELS=${DOMINO_MODELS:-"${DOMINO_HOME:-$HOME/.domino}/models"}
export CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-"${DOMINO_HOME:-$HOME/.domino}/native-target"}
case "$DOMINO_TARGET" in
  uno-q) test -n "${ANDROID_SERIAL:-}" && adb -s "$ANDROID_SERIAL" get-state | grep -qx device || echo 'Domino UNO Q unavailable. Use the offline notebook in Memories. Board controls remain disconnected.' >&2 ;;
  local) echo 'Using local device service. Companion and package controls still address the UNO Q.' ;;
  *) echo 'Choose uno-q or local' >&2; exit 2 ;;
esac
cargo build --locked --bin domino-desktop
exec "$CARGO_TARGET_DIR/debug/domino-desktop"
