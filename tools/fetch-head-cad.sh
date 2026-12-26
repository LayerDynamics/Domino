#!/bin/bash
# Usage: tools/fetch-head-cad.sh external-directory
set -euo pipefail
cd "$(dirname "$0")/.."
dest=${1:?Pass an empty external component directory}
mkdir -p "$dest"
# This manifest has no embedded commas. Require the pinned hash after extraction.
while IFS=, read -r name qty part url member hash; do
  if [[ "$name" == file ]]; then continue; fi
  hash=${hash%$'\r'}
  [[ ! -e "$dest/$name.brep" ]] || { echo "Use a clean directory" >&2; exit 1; }
  if [[ ! -f "$dest/$name" ]]; then
    echo "Fetching $part"
    curl -fLsS --retry 2 "$url" -o "$dest/$name.download"
    if [[ -n "$member" ]]; then
      unzip -p "$dest/$name.download" "$member" > "$dest/$name"
      if [[ "$name" == pi.step ]]; then unzip -p "$dest/$name.download" LICENSE.txt > "$dest/raspberry-pi-5-LICENSE.txt"; fi
    else
      mv "$dest/$name.download" "$dest/$name"
    fi
  fi
  (cd "$dest"; echo "$hash  $name" | shasum -a 256 -c -)
done < "${2:-mechanical/head-parts.csv}"
