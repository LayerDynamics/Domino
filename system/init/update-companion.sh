#!/bin/sh
# On Domino UNO Q, after staging a static binary as ~/domino/learning.next.
set -eu
test "$(hostname)" = domino
cd "$HOME/domino"
test -x learning.next
test -S /run/arduino-router.sock
state="$HOME/.local/state/domino"
image=$(docker inspect domino-companion --format '{{.Image}}')
docker run --rm --read-only --network none --cap-drop ALL --security-opt no-new-privileges \
 --user "$(id -u):$(id -g)" -v "$state:/state:ro" -v "$PWD/learning.next:/candidate:ro" \
 --entrypoint /candidate "$image" --check >/dev/null
save=$(mktemp -d "$PWD/profile.XXXXXXXX")
old=domino-companion-$(basename "$save")
cp -p domino "$save/"
echo "Prior executable and state in $save"
docker stop -t 2 domino-companion
docker rename domino-companion "$old" || { docker start domino-companion; exit 1; }
rollback(){
 if docker inspect domino-companion >/dev/null 2>&1; then
   docker stop -t 2 domino-companion
   docker rename domino-companion "$old-candidate"
 fi
 cp -p "$save/domino" domino
 docker rename "$old" domino-companion
 docker start domino-companion
}
trap rollback EXIT
cp -p "$state/memory.json" "$save/"
mv learning.next domino
./start-companion.sh
for i in 1 2 3 4 5; do
 sleep 1
 if ./companionctl status | jq -e --slurpfile old "$save/memory.json" '
   .created==$old[0].created and .curiosity==$old[0].curiosity and
   .sociability==$old[0].sociability and .profile.feedback==($old[0].learning.feedback // 0) and
   .idle_events>=$old[0].idle_events and (.decisions|type)=="array" and .face!=null
   ' ;then
   trap - EXIT
   exit 0
 fi
done
exit 1
