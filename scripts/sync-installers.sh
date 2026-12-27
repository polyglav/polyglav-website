#!/bin/sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
SRC="${1:-$ROOT/../replio/install.sh}"
DEST="$ROOT/cli/install.sh"

if [ ! -f "$SRC" ]; then
  echo "Missing Polyglav installer source: $SRC" >&2
  exit 1
fi

cp "$SRC" "$DEST"
chmod +x "$DEST"
echo "Copied $SRC to $DEST"
