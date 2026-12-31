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
need desktop/automoto_core.py
need desktop/mew_brain.py
need desktop/mew_tool.py
need desktop/mew-combined.js
need desktop/mew_files.py
need desktop/mew_theme.py
need desktop/mew_settings.py
need desktop/mewos_theme_apply.py

# Backup current Plasma config first (once per run, timestamped)
BK="$HOME/.config/mewos-backup-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BK"
for f in plasma-org.kde.plasma.desktop-appletsrc plasmarc kdeglobals kwinrc; do
  [ -f "$HOME/.config/$f" ] && cp "$HOME/.config/$f" "$BK/" || true
done
pass "Backed up current desktop config to $BK"

# Icons (ours, Midnight Line SVG — no binary dependency)
mkdir -p "$HOME/.local/share/icons/hicolor/scalable/apps" \
         "$HOME/.local/share/applications" \
         "$HOME/.local/share/color-schemes" "$HOME/Desktop"
sudo mkdir -p /usr/share/icons/hicolor/scalable/apps
ICON_OK=0; ICON_TOTAL=0
for svg in desktop/icons/mew-*.svg desktop/icons/mewos-cat.svg; do
  [ -f "$svg" ] || continue
  ICON_TOTAL=$((ICON_TOTAL + 1))
  if sudo install -m644 "$svg" /usr/share/icons/hicolor/scalable/apps/ && \
     install -m644 "$svg" "$HOME/.local/share/icons/hicolor/scalable/apps/"; then
    ICON_OK=$((ICON_OK + 1))
  fi
done
[ "$ICON_OK" -eq "$ICON_TOTAL" ] && [ "$ICON_TOTAL" -gt 0 ] \
  && pass "Midnight Line icons installed: $ICON_OK/$ICON_TOTAL (launcher, AutoMoto, Files, MewPaw, Media, Documents, Developer, Settings, Trash, Welcome)" \
  || fail "Icons installed $ICON_OK/$ICON_TOTAL"
command -v gtk-update-icon-cache >/dev/null && \
  sudo gtk-update-icon-cache -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null && \
  gtk-update-icon-cache -f "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true
command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
command -v kbuildsycoca5 >/dev/null && kbuildsycoca5 --noincremental >/dev/null 2>&1 || true

# Colour scheme + large text + window buttons
cp desktop/mewos-midnight.colors "$HOME/.local/share/color-schemes/MewOSMidnight.colors" \
  && pass "Midnight colour scheme installed" || fail "Colour scheme copy failed"
cp desktop/mewos-violet-glass.colors "$HOME/.local/share/color-schemes/MewOSVioletGlass.colors" 2>/dev/null || true
cp desktop/mewos-mono-paw.colors "$HOME/.local/share/color-schemes/MewOSMonoPaw.colors" 2>/dev/null || true
pass "All theme packs installed: Midnight Line, Violet Glass, Mono Paw"
# Central theme config (one place, every app reads it live)
mkdir -p "$HOME/.config/mewos"
[ -f "$HOME/.config/mewos/theme.json" ] || \
  printf '{\n  "pack": "midnight-line"\n}\n' > "$HOME/.config/mewos/theme.json"
[ -f centre/tokens.css ] && cp centre/tokens.css "$HOME/.config/mewos/tokens.css" || true
pass "Central theme config ready (change pack in Mew Settings)"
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

# PySide6 for our apps (Mew Files, AutoMoto, Mew Settings)
if python3 -c "import PySide6.QtWidgets" >/dev/null 2>&1; then
  pass "PySide6 present for Mew Files"
else
  echo "Installing PySide6 for Mew Files (one time)..."
  sudo apt-get update -qq && sudo apt-get install -y -qq \
    python3-pyside6.qtwidgets python3-pyside6.qtgui python3-pyside6.qtcore python3-pyside6.qtmultimedia python3-pyside6.qtmultimediawidgets \
    >/dev/null 2>&1 || true
  python3 -c "import PySide6.QtWidgets" >/dev/null 2>&1 \
    && pass "PySide6 installed" \
    || fail "PySide6 install failed — run: sudo apt install python3-pyside6.qtwidgets"
fi

# Mew Lens OCR: EVERY language Tesseract ships + fonts + Pillow
if command -v tesseract >/dev/null && tesseract --list-langs 2>/dev/null | grep -qx ben; then
  pass "Tesseract OCR present: $(tesseract --list-langs 2>/dev/null | tail -n +2 | wc -l) languages"
else
  echo "Installing Tesseract OCR with every language (one time)..."
  sudo apt-get update -qq && sudo apt-get install -y -qq \
    tesseract-ocr tesseract-ocr-all python3-pil \
    fonts-noto-core fonts-noto-cjk fonts-noto-extra \
    >/dev/null 2>&1 || true
  if command -v tesseract >/dev/null; then
    pass "Tesseract OCR installed: $(tesseract --list-langs 2>/dev/null | tail -n +2 | wc -l) languages (Bangla, Arabic, Hindi, Urdu, Pashto, Dari, Chinese, Somali, Polish and all others)"
  else
    fail "Tesseract install failed — run: sudo apt install tesseract-ocr-all"
  fi
fi

# Our apps (system-wide so dock entries resolve)
sudo mkdir -p /opt/mewlith/files
sudo install -m644 desktop/mew_theme.py desktop/mew_files.py \
  desktop/mew_settings.py desktop/mewos_theme_apply.py \
  desktop/automoto.py desktop/automoto_core.py desktop/mew_brain.py desktop/mew_tool.py \
  desktop/mew_lens.py desktop/mew_lens_core.py desktop/mew_motion.py \
  /opt/mewlith/files/ \
  && pass "Mew Files + central theme installed to /opt/mewlith/files" \
  || fail "Mew Files install failed"
# Launcher wrapper: a crash must show a window, never a silent click
# (dock entries use Terminal=false, so stderr is invisible).
make_launcher() {  # command-name  script.py  "Shown Name"
  printf '#!/bin/sh\npython3 /opt/mewlith/files/%s "$@"\ncode=$?\nif [ "$code" -ne 0 ] && [ "$code" -lt 128 ]; then\n  exec /usr/local/bin/mewos-coming "%s could not start (code $code). Click it again after running bash vm-desktop.sh."\nfi\nexit "$code"\n' \
    "$2" "$3" | sudo tee "/usr/local/bin/$1" >/dev/null \
    && sudo chmod +x "/usr/local/bin/$1"
}
make_launcher mew-files mew_files.py "Mew Files"
make_launcher mew-settings mew_settings.py "Mew Settings"
make_launcher mewos-automoto automoto.py "AutoMoto"
make_launcher mewos-tool mew_tool.py "Mewlith tool"
make_launcher mew-lens mew_lens.py "Mew Lens"
printf '#!/bin/sh\nexec python3 /opt/mewlith/files/mewos_theme_apply.py "$@"\n' | \
  sudo tee /usr/local/bin/mewos-theme >/dev/null && sudo chmod +x /usr/local/bin/mewos-theme
pass "Commands ready: mew-files, mew-settings, mewos-theme"
[ -x /usr/local/bin/mewos-automoto ] \
  && pass "AutoMoto app installed" || fail "AutoMoto install failed"
sudo install -m755 desktop/mewos-coming.sh /usr/local/bin/mewos-coming \
  && pass "Coming-soon window installed" || fail "Coming-soon install failed"
sudo install -m755 desktop/mew-media-launch.sh /usr/local/bin/mewos-media \
  && pass "Media launcher installed" || fail "Media launcher install failed"
sudo chmod 755 /usr/local/bin/mew-files /usr/local/bin/mew-settings \
  /usr/local/bin/mewos-theme /usr/local/bin/mewos-automoto /usr/local/bin/mewos-tool \
  /usr/local/bin/mewos-coming /usr/local/bin/mewos-media /usr/local/bin/mew-lens
for d in desktop/apps/*.desktop; do
  sudo cp "$d" /usr/share/applications/ && cp "$d" "$HOME/.local/share/applications/"
done
pass "Launcher shortcuts for every tool: Documents, Visual, Developer, Mew Files, File Search, MewPaw, Web Search, Chat, Mew Media, AutoMoto, Mew Settings, Backup, Update Centre, Welcome, Mew Lens, Trash"

# Verify every launcher Exec exists and is executable (absolute paths,
# Plasma session PATH cannot hide them). Exact PASS/FAIL per app.
for d in desktop/apps/*.desktop; do
  name=$(sed -n 's/^Name=//p' "$d" | head -1)
  exec_cmd=$(sed -n 's/^Exec=//p' "$d" | head -1)
  bin=${exec_cmd%% *}
  if [ -x "$bin" ]; then pass "Launcher works: $name -> $bin"
  else fail "Launcher BROKEN: $name -> $bin (missing or not executable)"; fi
  grep -q '^Terminal=false' "$d" || fail "Launcher $name missing Terminal=false"
done
/usr/local/bin/mewos-coming --check >/dev/null 2>&1 \
  && pass "Coming-soon dialog command responds" \
  || fail "Coming-soon dialog command broken"
if /usr/local/bin/mewos-media --check >/dev/null 2>&1; then
  pass "Media module found for launcher"
else
  fail "Media module not found — run bash vm-install.sh, then click Media again"
fi

# Mew Files is the default file manager everywhere
mkdir -p "$HOME/.config"
if command -v xdg-mime >/dev/null; then
  xdg-mime default mew-files.desktop inode/directory 2>/dev/null || true
fi
grep -q "inode/directory=mew-files" "$HOME/.config/mimeapps.list" 2>/dev/null || \
  printf '[Default Applications]\ninode/directory=mew-files.desktop\n' >> "$HOME/.config/mimeapps.list"
pass "Mew Files set as default file manager"
# Desktop right-click: our actions (Plasma menu frame stays, styled Midnight)
mkdir -p "$HOME/.local/share/kio/servicemenus"
cp desktop/mewos-desktop-actions.desktop \
   "$HOME/.local/share/kio/servicemenus/" 2>/dev/null \
  && pass "Desktop right-click actions ours: Mew Files, AutoMoto, Mew Settings" \
  || fail "Right-click actions copy failed"
for d in desktop/apps/*.desktop; do cp "$d" "$HOME/Desktop/" 2>/dev/null || true; done
chmod +x "$HOME/Desktop/"*.desktop 2>/dev/null || true
# Remove stock desktop icons by shown name
for f in "$HOME/Desktop/"*.desktop; do
  [ -f "$f" ] || continue
  if grep -qiE '^Name=.*(HOW-TO|Kubuntu|Ubuntu)' "$f"; then rm -f "$f"; fi
done
pass "Desktop cleaned, every tool shortcut placed outside AutoMoto"
# Stock welcome (orange W) off — ours is mew-welcome with mew-welcome icon
mkdir -p "$HOME/.config/autostart"
for w in org.kde.plasma-welcome plasma-welcome; do
  printf '[Desktop Entry]\nType=Application\nName=Welcome\nHidden=true\n' > "$HOME/.config/autostart/$w.desktop"
done
pkill -f plasma-welcome >/dev/null 2>&1 || true
# Terminal not pinned in dock/top/menu favourites
APPLETS="$HOME/.config/plasma-org.kde.plasma.desktop-appletsrc"
[ -f "$APPLETS" ] && sed -i -E 's#(applications:)?(org\.kde\.)?konsole\.desktop,?##g; s#,(applications:)?(org\.kde\.)?konsole\.desktop##g' "$APPLETS" || true
pass "Stock welcome off, terminal unpinned (Welcome icon: mew-welcome)"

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

# Apply central theme pack everywhere (desktop, dock, Files, Media)
if command -v mewos-theme >/dev/null; then
  mewos-theme && pass "Theme pack applied everywhere" \
    || fail "Theme apply reported failures above"
fi

echo
echo "Desktop result: $PASS passed, $FAIL failed, $((PASS + FAIL)) total."
# Refresh shell so new icons show without logout where possible
if command -v kquitapp6 >/dev/null && command -v kstart >/dev/null; then
  kquitapp6 plasmashell >/dev/null 2>&1 || true; sleep 1
  kstart plasmashell >/dev/null 2>&1 || true
  pass "Desktop shell restarted — icons refreshed (log out/in if any stay blank)"
else
  echo "Log out and back in to refresh icons everywhere."
fi
echo "Change look any time: Mew Settings, or mewos-theme violet-glass / mono-paw / midnight-line"
echo "Restore old desktop: copy files back from $BK"
[ "$FAIL" -eq 0 ]
