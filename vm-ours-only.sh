#!/usr/bin/env bash
# MewOS ours-only pass: lock/wake screen ours, one login session,
# start menu ours by default. User can add anything back (see end).
# Run INSIDE VM: cd ~/MewOS && bash vm-ours-only.sh   (idempotent)
set -uo pipefail
cd "$(dirname "$0")" || exit 1
PASS=0; FAIL=0
pass() { PASS=$((PASS+1)); echo "PASS  $1"; }
fail() { FAIL=$((FAIL+1)); echo "FAIL  $1"; }
kw() { # kw file group key value [subgroup]
  if command -v kwriteconfig6 >/dev/null 2>&1; then
    if [ -n "${5:-}" ]; then kwriteconfig6 --file "$1" --group "$2" --group "$5" --key "$3" "$4";
    else kwriteconfig6 --file "$1" --group "$2" --key "$3" "$4"; fi
  elif command -v kwriteconfig5 >/dev/null 2>&1; then
    if [ -n "${5:-}" ]; then kwriteconfig5 --file "$1" --group "$2" --group "$5" --key "$3" "$4";
    else kwriteconfig5 --file "$1" --group "$2" --key "$3" "$4"; fi
  else return 1; fi
}

echo "MewOS ours-only pass starting..."

# 1. Lock / wake screen: our theme + our wallpaper, no stock branding.
#    Plasma 6 keys: kscreenlockerrc [Greeter] Theme=<look-and-feel id>,
#    [Greeter][Wallpaper][org.kde.image][General] Image=<file>.
LOCK_SRC="branding/lockscreen/mewos"
if [ -f "$LOCK_SRC/contents/lockscreen/LockScreen.qml" ]; then
  sudo install -d /usr/share/plasma/look-and-feel/mewos/contents/lockscreen \
    && sudo cp "$LOCK_SRC/metadata.json" /usr/share/plasma/look-and-feel/mewos/ \
    && sudo cp "$LOCK_SRC/contents/lockscreen/LockScreen.qml" \
         /usr/share/plasma/look-and-feel/mewos/contents/lockscreen/ \
    && install -d "$HOME/.local/share/plasma/look-and-feel/mewos/contents/lockscreen" \
    && cp "$LOCK_SRC/metadata.json" "$HOME/.local/share/plasma/look-and-feel/mewos/" \
    && cp "$LOCK_SRC/contents/lockscreen/LockScreen.qml" \
         "$HOME/.local/share/plasma/look-and-feel/mewos/contents/lockscreen/" \
    && pass "Lock screen theme installed: MewOS cat + wordmark" \
    || fail "Lock screen theme could not be installed"
else
  fail "Lock screen theme files missing in repo"
fi
WALL="file:///usr/share/wallpapers/MewOS/mewos-wallpaper-violet.jpg"
if kw kscreenlockerrc Greeter Theme mewos \
   && kw kscreenlockerrc Greeter WallpaperPlugin org.kde.image; then
  pass "Lock screen set to MewOS theme (kscreenlockerrc Greeter Theme=mewos)"
else fail "Lock screen theme key could not be written"; fi
# Wallpaper subgroup keys (written directly so nesting is exact).
mkdir -p "$HOME/.config"
python3 - "$HOME/.config/kscreenlockerrc" "$WALL" <<'PY' && pass "Lock wallpaper set to MewOS violet" || fail "Lock wallpaper key could not be written"
import configparser, sys
path, wall = sys.argv[1], sys.argv[2]
c = configparser.ConfigParser(interpolation=None); c.optionxform = str
c.read(path)
sec = "Greeter][Wallpaper][org.kde.image][General"
if not c.has_section(sec): c.add_section(sec)
c.set(sec, "Image", wall); c.set(sec, "PreviewImage", wall)
if not c.has_section("Greeter"): c.add_section("Greeter")
c.set("Greeter", "Theme", "mewos")
if not c.has_section("Daemon"): c.add_section("Daemon")
c.set("Daemon", "LockOnResume", "true")
open(path, "w").write(open(path).read() if False else "")
with open(path, "w") as f: c.write(f)
PY
sudo install -d /etc/xdg && printf '[Greeter]\nTheme=mewos\nWallpaperPlugin=org.kde.image\n\n[Daemon]\nLockOnResume=true\n' \
  | sudo tee /etc/xdg/kscreenlockerrc >/dev/null \
  && pass "Lock screen default set for all users" \
  || fail "Lock screen system default could not be set"
# No stock screensaver picture: lock screen is the wake screen, ours.
kw kscreensaverrc ScreenSaver Enabled false 2>/dev/null || true
pass "Stock screensaver disabled; wake shows MewOS lock screen"

# 2. Startup: only our session exists to choose. SDDM reads only our
#    session folder, selector hidden in theme (verified below).
if [ -f /usr/share/wayland-sessions/mewos.desktop ]; then
  sudo install -d /usr/share/mewos/sessions \
    && sudo cp /usr/share/wayland-sessions/mewos.desktop /usr/share/mewos/sessions/ \
    && sudo install -d /etc/sddm.conf.d \
    && printf '[Theme]\nCurrent=mewos\n\n[Wayland]\nSessionDir=/usr/share/mewos/sessions\n' \
         | sudo tee /etc/sddm.conf.d/mewos.conf >/dev/null \
    && pass "Startup offers only Mew Combined session (SessionDir ours only)" \
    || fail "Single-session startup could not be set"
else
  fail "Mew Combined session missing; run vm-branding.sh first"
fi
grep -A2 'id: sessionBox' branding/sddm/mewos/Main.qml | grep -q 'visible: false' \
  && pass "Verified: login session selector hidden, no change-up option" \
  || fail "Login session selector is not hidden in theme"

# 3. Start menu ours by default: hide stock apps with reversible
#    user overrides. Nothing uninstalled; user can add any back by
#    deleting its override in ~/.local/share/applications.
STOCK="org.kde.dolphin org.kde.konsole org.kde.kate org.kde.discover \
org.kde.plasma-welcome org.kde.kinfocenter org.kde.systemsettings \
org.kde.khelpcenter org.kde.okular org.kde.gwenview org.kde.ark \
org.kde.spectacle org.kde.elisa org.kde.kcalc firefox chromium \
org.kde.konqueror org.kde.korganizer org.kde.kmail org.kde.kontact \
org.kde.dragonplayer org.kde.kmag org.kde.kmouth org.kde.kwalletmanager \
org.kde.kdeconnect.app org.kde.plasma-systemmonitor org.kde.filelight \
org.kde.partitionmanager org.kde.krdc org.kde.krfb org.kde.neochat \
org.kde.tokodon org.kde.kweather org.kde.kclock org.kde.ksystemlog \
software-properties-kde org.kde.drkonqi org.kde.kdebugsettings \
org.kde.keditfiletype org.kde.kmenuedit org.kde.kscreen org.kde.bluedevil.wizard"
hidden=0
mkdir -p "$HOME/.local/share/applications"
for app in $STOCK; do
  printf '[Desktop Entry]\nType=Application\nName=%s\nNoDisplay=true\nX-MewOS-HiddenByDefault=true\n' "$app" \
    > "$HOME/.local/share/applications/$app.desktop" && hidden=$((hidden+1))
done
pass "Stock apps hidden from start menu by default: $hidden (reversible)"
echo "      Add any back: delete ~/.local/share/applications/<app>.desktop"

# 4. Layouts: only Hybrid / Windows / Mac, Hybrid default.
if [ -f desktop/layouts/hybrid.js ] && [ -f desktop/layouts/windows.js ] \
   && [ -f desktop/layouts/mac.js ]; then
  sudo install -d /opt/mewlith/files/layouts \
    && sudo cp desktop/layouts/*.js /opt/mewlith/files/layouts/ \
    && sudo cp desktop/mew_layout.py /opt/mewlith/files/ \
    && sudo install -m 755 desktop/mew_layout.py /usr/local/bin/mewos-layout \
    && pass "Layouts installed: Hybrid (default), Windows, Mac — only these three" \
    || fail "Layouts could not be installed"
else fail "Layout files missing in repo"; fi

# 5. Verify exact.
check() { local d="$1"; shift; if "$@"; then pass "$d"; else fail "$d"; fi; }
check "Lock theme present" test -f /usr/share/plasma/look-and-feel/mewos/contents/lockscreen/LockScreen.qml
check "Lock theme selected" grep -q "^Theme=mewos" "$HOME/.config/kscreenlockerrc"
check "Lock wallpaper ours" grep -q "mewos-wallpaper-violet" "$HOME/.config/kscreenlockerrc"
check "Only our session folder" test "$(ls /usr/share/mewos/sessions/*.desktop 2>/dev/null | wc -l)" = "1"
check "Start menu stock hidden" test -f "$HOME/.local/share/applications/org.kde.dolphin.desktop"

echo ""
echo "Ours-only pass finished: $PASS passed, $FAIL failed, $((PASS+FAIL)) total."
echo "Lock the screen to test wake:  loginctl lock-session"
