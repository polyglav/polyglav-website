#!/bin/sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"

sync_asset() {
  src="$1"
  dest="$2"
  url="$3"
  if [ -f "$src" ]; then
    cp "$src" "$dest"
    echo "Copied $src to $dest"
  else
    curl -fsSL "$url" -o "$dest"
    echo "Downloaded $url to $dest"
  fi
}

sync_asset \
  "$ROOT/../hub/polyglav-hub.svg" \
  "$ROOT/assets/polyglav-hub.svg" \
  "https://raw.githubusercontent.com/polyglav/polyglav-hub/main/polyglav-hub.svg"

sync_asset \
  "$ROOT/../replio/polyglav.svg" \
  "$ROOT/assets/polyglav.svg" \
  "https://raw.githubusercontent.com/polyglav/polyglav/main/polyglav.svg"
