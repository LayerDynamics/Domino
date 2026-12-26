#!/bin/sh
# Run on UNO Q in ~/domino with thermal-demo and domino-driver installed.
set -eu
test "$(hostname)" = domino
d=./domino-driver
name=probe_$$
reject(){
 if output=$("$d" "$@" 2>&1); then exit 1; fi
 echo "$output"
}
"$d" read deskcpu
"$d" install "$name" ./thermal-demo
reject install "$name" ./thermal-demo | grep 'already installed'
reject install "${name}_bad" /bin/echo | grep 'wrong decoder protocol'
reject bind "$name" missing | grep 'missing or ambiguous'
"$d" bind "$name" cpuss0-thermal
reject remove "$name" | grep 'driver in use'
"$d" configure "$name" 2 off
reject read "$name" | grep disabled
"$d" configure "$name" 2 on
reject configure "$name" 9 on | grep 'expected gain'
"$d" list | grep "^$name cpuss0-thermal 2 on"
reading=$("$d" read "$name")
echo "$reading"
echo "$reading" | awk '$2=="cpuss0-thermal" && $3=="raw" && $6==2 && $8*1000-$4*2<0.01 && $8*1000-$4*2> -0.01 {ok=1} END{exit !ok}'
"$d" detach "$name"
"$d" remove "$name"
reject read "$name" | grep 'unknown driver'
"$d" read deskcpu
