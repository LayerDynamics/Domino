#!/bin/sh
# Linux/arm64. Build an image containing just the statically linked executable.
set -eu
test "$(hostname)" = domino
cd "$HOME/domino"
test -S /run/arduino-router.sock
test -x ./domino
mkdir -p -m700 "$HOME/.local/state/domino"
image=$(tar cf - domino | docker import -)
exec docker run -d --name domino-companion --restart unless-stopped --pull never \
 --network none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=2m,mode=1777 \
 --group-add "$(stat -c %g /run/arduino-router.sock)" --cap-drop ALL \
 --security-opt no-new-privileges --user "$(id -u):$(id -g)" \
 --log-opt max-size=1m --log-opt max-file=2 \
 -v /run/arduino-router.sock:/run/arduino-router.sock:ro \
 -v "$HOME/.local/state/domino:/state" \
 --entrypoint /domino "$image" serve
