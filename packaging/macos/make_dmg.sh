#!/usr/bin/env bash
# Builds the macOS disk image around dist/FX JPEG.app.
# Usage: packaging/macos/make_dmg.sh <version> [app path] [output dmg]
set -euo pipefail

VERSION="${1:?usage: make_dmg.sh <version> [app] [dmg]}"
APP="${2:-dist/FX JPEG.app}"
case "$(uname -m)" in
  arm64) MAC_LABEL=arm64 ;;
  *) MAC_LABEL=x64 ;;
esac
OUT="${3:-dist/FX-JPEG-${VERSION}-macOS-${MAC_LABEL}.dmg}"

if [ ! -d "$APP" ]; then
  echo "missing app bundle: $APP" >&2
  exit 1
fi

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

ditto "$APP" "$STAGE/FX JPEG.app"
ln -s /Applications "$STAGE/Applications"

cat > "$STAGE/READ ME.txt" <<'TEXT'
FX JPEG — install

1. Drag "FX JPEG.app" onto the Applications folder in this window.
2. Open Applications and right-click "FX JPEG" > Open (first launch only).
   This is needed because the app is signed locally, not notarised by Apple.
3. If macOS still refuses to open it, double-click "Remove quarantine.command"
   in this disk image; it clears the download flag for /Applications/FX JPEG.app.

The command it runs is:
   xattr -dr com.apple.quarantine "/Applications/FX JPEG.app"

Nothing is uploaded anywhere. Photos are processed on this Mac.

FX JPEG — instalare

1. Trage "FX JPEG.app" peste folderul Applications din această fereastră.
2. Deschide Applications și fă clic dreapta pe "FX JPEG" > Deschide (doar prima dată).
3. Dacă macOS refuză în continuare, dublu clic pe "Remove quarantine.command";
   șterge marcajul de descărcare pentru /Applications/FX JPEG.app.

Comenzile rulate:
   xattr -dr com.apple.quarantine "/Applications/FX JPEG.app"

Nimic nu este încărcat nicăieri. Fotografiile sunt procesate pe acest Mac.
TEXT

cat > "$STAGE/Remove quarantine.command" <<'SCRIPT'
#!/bin/bash
# Clears the quarantine flag so FX JPEG can start. Also runnable from a terminal.
set -u
APP="/Applications/FX JPEG.app"
if [ ! -d "$APP" ]; then
  APP="$HOME/Applications/FX JPEG.app"
fi
if [ ! -d "$APP" ]; then
  APP="$(cd "$(dirname "$0")" && pwd)/FX JPEG.app"
fi
if [ ! -d "$APP" ]; then
  echo "FX JPEG.app was not found. Drag it into Applications, then run this again."
  read -r -p "Press Return to close."
  exit 1
fi
xattr -dr com.apple.quarantine "$APP" 2>/dev/null
echo "Quarantine removed from $APP. You can open FX JPEG now."
read -r -p "Press Return to close."
SCRIPT
chmod +x "$STAGE/Remove quarantine.command"

rm -f "$OUT"
mkdir -p "$(dirname "$OUT")"
hdiutil create -volname "FX JPEG $VERSION" -srcfolder "$STAGE" -ov -format UDZO "$OUT"
echo "Built $OUT"
