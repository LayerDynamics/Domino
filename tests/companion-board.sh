#!/bin/sh
# On UNO Q with a staged static ARM64 learning.next. No shared state or router.
set -eu
test "$(hostname)" = domino
bin=${DOMINO_CANDIDATE:-"$HOME/domino/learning.next"}
test -x "$bin"
image=$(docker inspect domino-companion --format '{{.Image}}')
id=$(docker run -d --network none --read-only --tmpfs /tmp:mode=1777 --cap-drop ALL --security-opt no-new-privileges -v /state -v "$bin:/candidate:ro" --entrypoint /candidate "$image" serve)
trap 'docker rm -fv "$id" >/dev/null' EXIT
run() { docker exec "$id" /candidate "$1"; }
ready() {
 for i in 1 2 3 4 5; do
  if run status 2>/dev/null |jq -e '.profile' >/dev/null;then return;fi
  sleep 1
 done
 exit 1
}
ready
base=$(run status)
echo "$base"|jq '{curiosity,sociability,profile}'
run more-curious|jq -e '.result=="saved"'
run less-curious|jq -e '.result=="cooldown"'
docker restart -t 1 "$id" >/dev/null
ready
run status |jq -e --argjson base "$base" '.curiosity==$base.curiosity and .profile.preferences.curious==1 and .profile.weights.curious>$base.profile.weights.curious'
sleep 31
run status |jq -e 'select(.idle_events>0 and (.decisions|length)>0) | {idle_events,mood,decisions,profile}'
run less-curious |jq -e '.result=="saved" and .profile.preferences.curious==0'
run more-playful |jq -e '.result=="saved"'
run forget-learning|jq -e '.result=="cleared"'
for i in 1 2;do
 docker restart -t 1 "$id" >/dev/null
 ready
 run status|jq -e --argjson base "$base" '.curiosity==$base.curiosity and .sociability==$base.sociability and .profile.feedback==0 and .profile.episodes==[] and .decisions==[] and .idle_events>0'
done
# Exercise a full diary without advancing the board clock or touching owner data.
run shape-93 | jq -e '.result=="discovered"'
docker stop -t 1 "$id" >/dev/null
profile=$(docker cp "$id:/state/memory.json" - | tar -xOf - | jq -ce '
  select(.learning.episodes[-1][1]=="shape") |
  .learning.episodes = [.learning.episodes[-1]] + [range(63) | [(now|floor),"energy","resting"]]
')
test -n "$profile"
scratch=$(mktemp -d "$HOME/domino/test-memory.XXXXXXXX")
trap 'rm -f "$scratch/memory.json"; rmdir "$scratch"; docker rm -fv "$id" >/dev/null' EXIT
printf '%s' "$profile" > "$scratch/memory.json"
docker cp "$scratch/memory.json" "$id:/state/memory.json"
docker start "$id" >/dev/null
ready
run --check | jq -e '(.learning.episodes|length)==64'
run more-curious | jq -e '.result=="saved"'
docker restart -t 1 "$id" >/dev/null
ready
run shape-93 | jq -e 'select(.result=="familiar") | {result,idle_events}'
run forget-learning | jq -e '.result=="cleared"'
run shape-93 | jq -e 'select(.result=="discovered") | {result,idle_events}'
