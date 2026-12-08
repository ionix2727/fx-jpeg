#!/usr/bin/env bash
# Packages dist/FX JPEG/ as a .deb and a portable .tar.gz for Ubuntu and similar.
# Usage: packaging/linux/package.sh <version> [dist app dir]
set -euo pipefail

VERSION="${1:?usage: package.sh <version> [app dir]}"
APP_DIR="${2:-dist/FX JPEG}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT_DIR="$ROOT/dist"

if [ ! -d "$APP_DIR" ]; then
  echo "missing PyInstaller output: $APP_DIR" >&2
  exit 1
fi

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

install -d "$STAGE/DEBIAN" "$STAGE/opt/fx-jpeg" "$STAGE/usr/bin" \
  "$STAGE/usr/share/applications" "$STAGE/usr/share/icons/hicolor/512x512/apps"
cp -a "$APP_DIR/." "$STAGE/opt/fx-jpeg/"
ln -s "/opt/fx-jpeg/FX JPEG" "$STAGE/usr/bin/fx-jpeg"
install -m 644 "$ROOT/packaging/linux/fx-jpeg.desktop" \
  "$STAGE/usr/share/applications/fx-jpeg.desktop"
install -m 644 "$ROOT/assets/icon.png" \
  "$STAGE/usr/share/icons/hicolor/512x512/apps/fx-jpeg.png"

SIZE_KB="$(du -sk "$STAGE/opt" | cut -f1)"
# dpkg can report a host triple (e.g. darwin-arm64) when it is not the Debian
# dpkg, so only trust it when it names a Debian architecture.
ARCH="$(dpkg --print-architecture 2>/dev/null || true)"
case "$ARCH" in
  amd64|arm64|armhf|i386) ;;
  *)
    case "$(uname -m)" in
      x86_64) ARCH=amd64 ;;
      aarch64|arm64) ARCH=arm64 ;;
      *) ARCH=amd64 ;;
    esac
    ;;
esac
case "$ARCH" in
  amd64) LABEL=x64 ;;
  arm64) LABEL=arm64 ;;
  *) LABEL="$ARCH" ;;
esac
cat > "$STAGE/DEBIAN/control" <<CONTROL
Package: fx-jpeg
Version: $VERSION
Section: graphics
Priority: optional
Architecture: $ARCH
Maintainer: FxStudio.ro Team <contact@fxstudio.ro>
Installed-Size: $SIZE_KB
Depends: libc6 (>= 2.35), libstdc++6, libgl1, libegl1, libdbus-1-3, libfontconfig1, libxkbcommon-x11-0,
 libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1,
 libxcb-randr0, libxcb-render-util0, libxcb-shape0, libxcb-sync1,
 libxcb-xfixes0, libxcb-xinerama0, libxcb-xkb1
Homepage: https://github.com/ionix2727/fx-jpeg
Description: Local JPEG optimizer with a verified lossless mode
 FX JPEG compares optimized JPEG variants, decodes each one and keeps the
 smallest result that still matches the original pixels. Visual modes trade a
 measured amount of fidelity for a much smaller file.
 .
 Everything runs on the computer: no account, no upload, no telemetry.
CONTROL
chmod 644 "$STAGE/DEBIAN/control"

# Prove the installed app works. A failure is reported, not fatal: apt would
# otherwise leave the package half-configured.
cat > "$STAGE/DEBIAN/postinst" <<'POSTINST'
#!/bin/sh
set -e
if [ "$1" = configure ]; then
  if "/opt/fx-jpeg/FX JPEG" --self-test; then
    echo "FX JPEG: self-check passed."
  else
    echo "WARNING: FX JPEG is installed, but its self-check failed (see above)." >&2
  fi
fi
POSTINST
chmod 755 "$STAGE/DEBIAN/postinst"

DEB="$OUT_DIR/FX-JPEG-${VERSION}-Linux-${LABEL}.deb"
TARBALL="$OUT_DIR/FX-JPEG-${VERSION}-Linux-${LABEL}.tar.gz"
mkdir -p "$OUT_DIR"
rm -f "$DEB" "$TARBALL"
dpkg-deb --root-owner-group --build "$STAGE" "$DEB"
tar -C "$(dirname "$APP_DIR")" -czf "$TARBALL" "$(basename "$APP_DIR")"
echo "Built $DEB"
echo "Built $TARBALL"
