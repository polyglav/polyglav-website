#!/bin/sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
OUT="$ROOT/assets/shots"
TMP="${TMPDIR:-/tmp}/polyglav-hub-shots"
DEMO="file://$ROOT/hub/demo/index.html"

mkdir -p "$OUT" "$TMP"

capture() {
  name="$1"
  hash="$2"
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars \
    --window-size=1440,900 --virtual-time-budget=2500 \
    --screenshot="$TMP/$name.png" "$DEMO$hash" >/dev/null 2>&1
  cwebp -quiet -q 82 "$TMP/$name.png" -o "$OUT/hub-$name.webp"
  echo "Wrote assets/shots/hub-$name.webp"
}

capture home "#/home"
capture pages "#/a/pages/pages/p1"
capture databases "#/a/databases/databases/db1?view=v1"
capture polyglav "#/a/polyglav/chat/sess1"
