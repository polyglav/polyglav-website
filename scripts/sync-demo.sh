#!/bin/sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
SRC="${1:-$ROOT/../hub/demo/index.html}"
DEST="$ROOT/hub/demo/index.html"

if [ ! -f "$SRC" ]; then
  echo "Missing Hub demo source: $SRC" >&2
  exit 1
fi

mkdir -p "$(dirname "$DEST")"
cp "$SRC" "$DEST"
echo "Copied $SRC to $DEST"
