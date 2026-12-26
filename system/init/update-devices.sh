#!/bin/sh
# UNO Q: stage an ARM64 binary as ~/domino/devices.next before invoking.
set -eu
test "$(hostname)" = domino
cd "$HOME/domino"
test -x devices.next
dir="$HOME/.local/state/domino-lab"
save=$(mktemp -d "$HOME/domino/backup.XXXXXXXX")
cp "$dir/lab.json" "$save/"
DOMINO_LAB="$save" ./devices.next check
old=domino-devices-$(basename "$save")
docker stop -t 2 domino-devices
docker rename domino-devices "$old" || { docker start domino-devices; exit 1; }
mv domino-devices "$save/"
mv devices.next domino-devices
if ./start-devices.sh; then
 for i in 1 2 3 4 5; do
 sleep 1
 if printf '%s' '{"op":"read"}'|./domino-devices client >/dev/null;then echo "Prior executable in $save";exit 0;fi
 done
 docker stop domino-devices
 docker rename domino-devices "$old-failed"
fi
mv domino-devices "$save/failed"
mv "$save/domino-devices" .
docker rename "$old" domino-devices
docker start domino-devices
exit 1
