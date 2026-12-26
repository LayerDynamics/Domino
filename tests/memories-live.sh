#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ANDROID_SERIAL:?Set ANDROID_SERIAL to the UNO Q serial}"
export REAL_ADB=$(command -v adb)
export DOMINO_LAB=$(mktemp -d "${CARGO_TARGET_DIR:?}/memories.XXXXXXXX")
export DOMINO_TARGET=uno-q
cargo build --locked --bin domino-desktop
export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld
cargo build --locked --release --target aarch64-unknown-linux-musl --bin domino-devices
board(){ "$REAL_ADB" -s "$ANDROID_SERIAL" shell -T "$@"; }
image=$(board "docker inspect domino-companion --format '{{.Image}}'")
[[ $image =~ ^sha256:[a-f0-9]{64}$ ]]
C2_ID=$(board "docker create --network none --read-only --tmpfs /tmp:mode=1777 --cap-drop ALL --security-opt no-new-privileges -v /state -e DOMINO_LAB=/state --entrypoint /state/domino-devices $image")
[[ $C2_ID =~ ^[a-f0-9]{64}$ ]]
export C2_ID
stop_ui(){
 if [[ -n ${pid:-} ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" || true; unset pid; fi
}
cleanup(){ stop_ui; board "docker rm -fv $C2_ID"; }
trap cleanup EXIT
COPYFILE_DISABLE=1 tar --no-xattrs -C "$CARGO_TARGET_DIR/aarch64-unknown-linux-musl/release" -cf - domino-devices | board "docker cp - $C2_ID:/state/"
cat > "$DOMINO_LAB/adb" <<'ADB'
#!/bin/bash
set -eu
[[ $1 == -s && $2 == "$ANDROID_SERIAL" && $3 == shell ]] || exit 2
case "$4" in
 -T) [[ $5 == '~/domino/domino-devices client' ]] || exit 2
 exec "$REAL_ADB" -s "$2" shell -T "docker exec -i $C2_ID /state/domino-devices client";;
 '/home/arduino/domino/companionctl greet') [[ ${LIVE_CASE:-} == gaze ]] || exit 2
 exec "$REAL_ADB" "$@";;
 '/home/arduino/domino/companionctl status') exec "$REAL_ADB" "$@";;
 *) exit 2;;
esac
ADB
chmod 700 "$DOMINO_LAB/adb"
phase(){
 PATH="$DOMINO_LAB:$PATH" "$CARGO_TARGET_DIR/debug/domino-desktop" >>"$DOMINO_LAB/desktop.log" 2>&1 &
 pid=$!
 sleep 1
 kill -0 "$pid"
 PHASE="$1" node tests/desktop.cjs
 stop_ui
}
start(){ board "docker start $C2_ID && sleep 1 && docker logs --tail 2 $C2_ID"; }
stop(){ board "docker stop -t 1 $C2_ID"; }
start
case ${LIVE_CASE:-} in gaze|servo|motor|neck) phase "$LIVE_CASE"; exit 0;; esac
phase share
stop
start
phase recover-note
stop
phase offline
start
phase merge
stop
start
phase reopen
cat "$DOMINO_LAB/notebook.json"
