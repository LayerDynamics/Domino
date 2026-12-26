#!/bin/bash
# Requires CARGO_TARGET_DIR, external scratch root, Chrome and playwright-core.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ANDROID_SERIAL:?Set ANDROID_SERIAL to the UNO Q serial}"
export REAL_ADB=$(command -v adb)
export DOMINO_LAB=$(mktemp -d "${CARGO_TARGET_DIR:?}/personality.XXXXXXXX")
export C1_SELECTOR=$DOMINO_LAB/id
export DOMINO_TARGET=uno-q
cargo build --locked --bin domino-desktop
board(){ "$REAL_ADB" -s "$ANDROID_SERIAL" shell -T "$@"; }
image=$(board "docker inspect domino-companion --format '{{.Image}}'")
[[ $image =~ ^sha256:[a-f0-9]{64}$ ]]
ids=()
cleanup(){
  if [[ -n ${pid:-} ]]; then kill "$pid" 2>/dev/null || true; fi
  for id in "${ids[@]}"; do board "docker rm -fv $id" >/dev/null; done
}
trap cleanup EXIT
for side in 1 2; do
  id=$(board "docker create --network none --read-only --tmpfs /tmp:mode=1777 --cap-drop ALL --security-opt no-new-privileges -v /state --entrypoint /domino $image serve")
  [[ $id =~ ^[0-9a-f]{64}$ ]]
  ids+=("$id")
done
a=${ids[0]}
b=${ids[1]}
board "docker start $a && sleep 2 && docker stop -t 1 $a && docker cp $a:/state/memory.json - | docker cp -a - $b:/state/"
for id in "$a" "$b"; do board "docker cp $id:/state/memory.json - | tar -xOf - | sha256sum" > "$DOMINO_LAB/$id"; done
cmp "$DOMINO_LAB/$a" "$DOMINO_LAB/$b"
cat "$DOMINO_LAB/$a"
board "docker start $a $b && sleep 1 && docker exec $a /domino status >/dev/null && docker exec $b /domino status >/dev/null"
# Redirect only Studio's companion commands to real /domino in these two containers.
export C1_A=$a C1_B=$b
cat > "$DOMINO_LAB/adb" <<'ADB'
#!/bin/bash
set -eu
[[ $1 == -s && $2 == "$ANDROID_SERIAL" && $3 == shell && $4 == '/home/arduino/domino/companionctl '* ]] || exit 2
id=$(cat "$C1_SELECTOR")
[[ $id == "$C1_A" || $id == "$C1_B" ]] || exit 2
cmd=${4##* }
case "$cmd" in status|more-curious|less-curious) exec "$REAL_ADB" -s "$2" shell -T "docker exec $id /domino $cmd";; *) exit 2;; esac
ADB
chmod 700 "$DOMINO_LAB/adb"
PATH="$DOMINO_LAB:$PATH" "$CARGO_TARGET_DIR/debug/domino-desktop" >"$DOMINO_LAB/desktop.log" 2>&1 &
pid=$!
sleep 1
kill -0 "$pid"
node tests/personality-live.cjs "$a" "$b"
