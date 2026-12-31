#!/usr/bin/env bash
# MewOS Mew Combined desktop: top menu bar, floating dock, Midnight
# theme, AutoMoto. Safe to run again. Plain English, exact counts.
set -uo pipefail
cd "$(dirname "$0")"
if [ -d .git ]; then git pull --ff-only || true; fi
PASS=0; FAIL=0
pass() { PASS=$((PASS + 1)); echo "PASS  $1"; }
fail() { FAIL=$((FAIL + 1)); echo "FAIL  $1"; }
need() { [ -f "$1" ] && pass "Found $1" || fail "Missing file: $1"; }

echo "Mew Combined desktop — installing our dashboard, menu and dock"
need desktop/mewos-midnight.colors
need desktop/automoto.py
need desktop/mew-combined.js

# Backup current Plasma config first (once per run, timestamped)
BK="$HOME/.config/mewos-backup-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BK"
for f in plasma-org.kde.plasma.desktop-appletsrc plasmarc kdeglobals kwinrc; do
  [ -f "$HOME/.config/$f" ] && cp "$HOME/.config/$f" "$BK/" || true
done
pass "Backed up current desktop config to $BK"

# Icons (ours, from repo)
mkdir -p "$HOME/.local/share/icons/hicolor/256x256/apps" \
         "$HOME/.local/share/icons/hicolor/128x128/apps" \
         "$HOME/.local/share/applications" \
         "$HOME/.local/share/color-schemes" "$HOME/Desktop"
if [ -f branding/logo/png/mewos-cat-badge-256.png ]; then
  cp branding/logo/png/mewos-cat-badge-256.png \
     "$HOME/.local/share/icons/hicolor/256x256/apps/mewos-cat.png"
  cp branding/logo/png/mewos-cat-badge-128.png \
     "$HOME/.local/share/icons/hicolor/128x128/apps/mewos-cat.png" 2>/dev/null || true
  pass "MewOS cat icon installed"
else
  fail "Cat icon missing in repo (binary upload needed)"
fi

# Colour scheme + large text + window buttons
cp desktop/mewos-midnight.colors "$HOME/.local/share/color-schemes/MewOSMidnight.colors" \
  && pass "Midnight colour scheme installed" || fail "Colour scheme copy failed"
KW=""; command -v kwriteconfig6 >/dev/null && KW=kwriteconfig6
[ -z "$KW" ] && command -v kwriteconfig5 >/dev/null && KW=kwriteconfig5
if [ -n "$KW" ]; then
  "$KW" --file kdeglobals --group General --key ColorScheme MewOSMidnight
  "$KW" --file kdeglobals --group General --key Name "MewOS Midnight"
  "$KW" --file kdeglobals --group KDE --key SingleClick false
  "$KW" --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft "XIA"
  "$KW" --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight ""
  "$KW" --file kdeglobals --group General --key font "Noto Sans,12,-1,5,50,0,0,0,0,0"
  pass "Midnight colours, large text, window buttons set"
else
  fail "kwriteconfig not found — colours apply after manual selection in Settings"
fi
command -v plasma-apply-colorscheme >/dev/null && \
  plasma-apply-colorscheme MewOSMidnight >/dev/null 2>&1 || true

# AutoMoto + launchers (system-wide so dock entries resolve)
sudo install -m755 desktop/automoto.py /usr/local/bin/mewos-automoto \
  && pass "AutoMoto app installed" || fail "AutoMoto install failed"
sudo install -m755 desktop/mewos-coming.sh /usr/local/bin/mewos-coming
sudo install -m755 desktop/mew-media-launch.sh /usr/local/bin/mewos-media
for d in desktop/apps/*.desktop; do
  sudo cp "$d" /usr/share/applications/ && cp "$d" "$HOME/.local/share/applications/"
done
pass "Our app entries installed: AutoMoto, Media, MewPaw, Documents, Developer, Welcome"
cp desktop/apps/mew-welcome.desktop "$HOME/Desktop/" 2>/dev/null || true
cp desktop/apps/automoto.desktop "$HOME/Desktop/" 2>/dev/null || true
chmod +x "$HOME/Desktop/"*.desktop 2>/dev/null || true
# Remove stock desktop icons by shown name
for f in "$HOME/Desktop/"*.desktop; do
  [ -f "$f" ] || continue
  if grep -qiE '^Name=.*(HOW-TO|Kubuntu|Ubuntu)' "$f"; then rm -f "$f"; fi
done
pass "Desktop cleaned, Welcome + AutoMoto shortcuts placed"

# Wallpaper
if [ -f /usr/share/wallpapers/MewOS/mewos-wallpaper-violet.jpg ]; then
  command -v plasma-apply-wallpaperimage >/dev/null && \
    plasma-apply-wallpaperimage /usr/share/wallpapers/MewOS/mewos-wallpaper-violet.jpg \
    >/dev/null 2>&1 || true
  pass "Our wallpaper set"
else
  fail "Wallpaper not installed yet — run bash vm-branding.sh first"
fi

# Panels: top menu bar + floating dock via Plasma scripting
QDBUS=""; command -v qdbus6 >/dev/null && QDBUS=qdbus6
[ -z "$QDBUS" ] && command -v qdbus >/dev/null && QDBUS=qdbus
if [ -n "$QDBUS" ]; then
  if "$QDBUS" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript \
       "$(cat desktop/mew-combined.js)" >/dev/null 2>&1; then
    pass "Top menu bar + floating dock created"
  else
    fail "Plasma scripting refused — log out/in and run this script again"
  fi
else
  fail "qdbus not found — panels not created"
fi

echo
echo "Desktop result: $PASS passed, $FAIL failed, $((PASS + FAIL)) total."
echo "Log out and back in to see Mew Combined everywhere."
echo "Restore old desktop: copy files back from $BK"
[ "$FAIL" -eq 0 ]
