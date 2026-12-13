#!/usr/bin/env bash
# Build mouse-wheel-overlay_1.0.0_all.deb (no compilation, just staging).
set -euo pipefail
cd "$(dirname "$0")"

VERSION="1.0.2"
APP="mouse-wheel-overlay"
ROOT="build/deb-root"
OUT="build/${APP}_${VERSION}_all.deb"

rm -rf "$ROOT"
mkdir -p "$ROOT/DEBIAN" \
         "$ROOT/usr/share/$APP/src" \
         "$ROOT/usr/lib/$APP" \
         "$ROOT/usr/bin" \
         "$ROOT/usr/share/applications" \
         "$ROOT/usr/share/icons/hicolor/scalable/apps" \
         "$ROOT/usr/share/doc/$APP"

# App code -> /usr/share/mouse-wheel-overlay
install -m 644 main.py "$ROOT/usr/share/$APP/main.py"
install -m 644 src/*.py "$ROOT/usr/share/$APP/src/"
touch "$ROOT/usr/lib/$APP/.keep"   # site-path hook point (kept for future use)

# Launcher, desktop entry, icon
install -m 755 packaging/$APP.launcher "$ROOT/usr/bin/$APP"
install -m 644 packaging/$APP.desktop "$ROOT/usr/share/applications/$APP.desktop"
install -m 644 packaging/$APP.svg "$ROOT/usr/share/icons/hicolor/scalable/apps/$APP.svg"

# Docs
for f in README.md NOTES.md; do
  [ -f "$f" ] && install -m 644 "$f" "$ROOT/usr/share/doc/$APP/$f"
done
gzip -n -9 -c "$ROOT/usr/share/doc/$APP/README.md" \
  > "$ROOT/usr/share/doc/$APP/changelog.gz" 2>/dev/null || \
  printf "mouse-wheel-overlay (%s) initial package\n" "$VERSION" \
  | gzip -n -9 > "$ROOT/usr/share/doc/$APP/changelog.gz"

# Debian control
sed "s/@VERSION@/$VERSION/" packaging/control > "$ROOT/DEBIAN/control"

dpkg-deb --build --root-owner-group "$ROOT" "$OUT"
echo "Built: $OUT"
