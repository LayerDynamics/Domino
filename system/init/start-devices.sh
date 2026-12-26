#!/bin/sh
# UNO Q Linux sandbox. Only virtual peripherals and private storage.
set -eu
cd "$HOME/domino"
test -x ./domino-devices
test "$(hostname)" = domino
dir="$HOME/.local/state/domino-lab"
mkdir -p -m700 "$dir"
image=$(docker inspect domino-companion --format '{{.Image}}')
exec docker run -d --name domino-devices --restart unless-stopped --pull never \
 --read-only --network none --user "$(id -u):$(id -g)" --cap-drop ALL \
 --security-opt no-new-privileges --memory 96m --pids-limit 24 \
 --env DOMINO_LAB=/state --log-opt max-size=1m --log-opt max-file=2 \
 --group-add "$(stat -c %g /run/arduino-router.sock)" -v /run/arduino-router.sock:/run/arduino-router.sock:ro \
 -v "$HOME/.local/state/domino:/identity:ro" \
 -v "$dir:/state" -v "$PWD/domino-devices:/devices:ro" --entrypoint /devices "$image"
