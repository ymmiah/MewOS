#!/usr/bin/env bash
# MewOS VM branding pass: our name, logo and branding everywhere.
# Run INSIDE the MewOS VM:  cd ~/MewOS && bash vm-branding.sh
# Safe to run again (idempotent). Plain English, exact counts.
# Missing files are reported as plain FAIL lines; nothing is faked.
set -uo pipefail
cd "$(dirname "$0")" || exit 1

PASS=0
FAIL=0
pass() { PASS=$((PASS + 1)); echo "PASS  $1"; }
fail() { FAIL=$((FAIL + 1)); echo "FAIL  $1"; }

echo "MewOS branding pass starting..."

# 1. Get the newest files from GitHub.
if [ -d .git ]; then
  if git pull --ff-only; then
    pass "Updated from GitHub (git pull)"
  else
    fail "git pull did not finish cleanly; using files already here"
  fi
else
  fail "No .git folder here; using files already here"
fi

# Helper: check every needed file exists before copying anything.
# Prints one plain FAIL line per missing file. Returns 0 if all present.
need_files() {
  local missing=0 f
  for f in "$@"; do
    if [ ! -f "$f" ]; then
      echo "FAIL  Missing file: $f"
      missing=1
    fi
  done
  return "$missing"
}

# 2. Login screen (SDDM theme).
SDDM_SRC="branding/sddm/mewos"
if need_files "$SDDM_SRC/Main.qml" "$SDDM_SRC/metadata.desktop" \
              "$SDDM_SRC/theme.conf" "$SDDM_SRC/cat.png" \
              "$SDDM_SRC/wallpaper.jpg" "$SDDM_SRC/wordmark.png"; then
  if sudo install -d /usr/share/sddm/themes/mewos \
     && sudo cp "$SDDM_SRC"/* /usr/share/sddm/themes/mewos/ \
     && sudo install -d /etc/sddm.conf.d \
     && printf '[Theme]\nCurrent=mewos\n' | sudo tee /etc/sddm.conf.d/mewos.conf >/dev/null; then
    pass "Login screen theme installed and set (SDDM: mewos)"
  else
    fail "Login screen theme could not be installed"
  fi
else
  fail "Login screen theme skipped: files above are not in the repo yet"
fi

# 3. Boot splash (Plymouth theme).
PLY_SRC="branding/plymouth/mewos"
if need_files "$PLY_SRC/mewos.plymouth" "$PLY_SRC/mewos.script" \
              "$PLY_SRC/cat-open.png" "$PLY_SRC/cat-blink.png" \
              "$PLY_SRC/dot.png" "$PLY_SRC/fill.png" \
              "$PLY_SRC/track.png" "$PLY_SRC/wordmark.png"; then
  if sudo install -d /usr/share/plymouth/themes/mewos \
     && sudo cp "$PLY_SRC/mewos.plymouth" "$PLY_SRC/mewos.script" \
                "$PLY_SRC"/*.png /usr/share/plymouth/themes/mewos/; then
    pass "Boot splash files installed (Plymouth: mewos)"
    # Register with update-alternatives first (Ubuntu route), then set
    # default with -R so the boot image is rebuilt in the same step.
    # Without registration, plymouth-set-default-theme can leave the
    # stock theme selected and the old logo still shows at boot.
    sudo update-alternatives --install /usr/share/plymouth/themes/default.plymouth \
        default.plymouth /usr/share/plymouth/themes/mewos/mewos.plymouth 200 >/dev/null 2>&1 || true
    sudo update-alternatives --set default.plymouth \
        /usr/share/plymouth/themes/mewos/mewos.plymouth >/dev/null 2>&1 || true
    echo "Rebuilding boot image with MewOS splash, this takes a moment..."
    if command -v plymouth-set-default-theme >/dev/null 2>&1 \
       && sudo plymouth-set-default-theme -R mewos; then
      pass "Boot splash set as default and boot image rebuilt (-R)"
    elif sudo update-initramfs -u -k all; then
      pass "Boot image rebuilt with MewOS splash (alternatives route)"
    else
      fail "Boot splash could not be set / boot image rebuild failed"
    fi
    CURRENT_THEME="$(plymouth-set-default-theme 2>/dev/null || true)"
    if [ "$CURRENT_THEME" = "mewos" ]; then
      pass "Verified: default boot theme is mewos"
    else
      fail "Verified default boot theme is '${CURRENT_THEME:-unknown}', not mewos"
    fi
  else
    fail "Boot splash files could not be copied"
  fi
else
  fail "Boot splash skipped: files above are not in the repo yet"
fi

# 4. Wallpapers.
WALL_SRC="branding/wallpapers"
WALL_DEST="/usr/share/wallpapers/MewOS"
if sudo install -d "$WALL_DEST"; then
  copied=0
  for f in "$WALL_SRC"/*.jpg "$WALL_SRC"/*.webp; do
    [ -f "$f" ] || continue
    if sudo cp "$f" "$WALL_DEST/"; then
      copied=$((copied + 1))
    fi
  done
  if [ "$copied" -gt 0 ]; then
    pass "Wallpapers installed: $copied file(s) in $WALL_DEST"
  else
    fail "No wallpaper files found in $WALL_SRC (not in the repo yet)"
  fi
else
  fail "Could not create $WALL_DEST"
fi

# Set the desktop wallpaper to our violet one, if present.
WALL_MAIN="$WALL_DEST/mewos-wallpaper-violet.jpg"
if [ -f "$WALL_MAIN" ]; then
  if command -v plasma-apply-wallpaperimage >/dev/null 2>&1; then
    if plasma-apply-wallpaperimage "$WALL_MAIN"; then
      pass "Desktop wallpaper set to MewOS violet"
    else
      fail "Desktop wallpaper could not be set (plasma-apply-wallpaperimage)"
    fi
  else
    fail "plasma-apply-wallpaperimage not available; wallpaper file is installed, set it in Settings"
  fi
else
  fail "Desktop wallpaper not set: $WALL_MAIN is missing"
fi

# 5. Startup sound (placeholder until the brand-kit sound arrives).
SND_SRC="startup-sound"
if need_files "$SND_SRC/sound-theme/mewos/index.theme" \
              "$SND_SRC/autostart/mewos-play-startup-sound" \
              "$SND_SRC/autostart/mewos-startup-sound.desktop"; then
  ogg_count=0
  for f in "$SND_SRC"/sound-theme/mewos/stereo/*.ogg; do
    [ -f "$f" ] && ogg_count=$((ogg_count + 1))
  done
  if [ "$ogg_count" -eq 0 ]; then
    fail "Startup sound skipped: no .ogg sound files in the repo yet"
  elif sudo mkdir -p /usr/share/sounds/mewos/stereo \
       && sudo cp "$SND_SRC/sound-theme/mewos/index.theme" /usr/share/sounds/mewos/ \
       && sudo cp "$SND_SRC"/sound-theme/mewos/stereo/*.ogg /usr/share/sounds/mewos/stereo/ \
       && sudo install -m 755 "$SND_SRC/autostart/mewos-play-startup-sound" /usr/local/bin/ \
       && sudo mkdir -p /etc/xdg/autostart \
       && sudo cp "$SND_SRC/autostart/mewos-startup-sound.desktop" /etc/xdg/autostart/; then
    pass "Startup sound installed: $ogg_count sound file(s), plays at login"
    echo "      Test it now: /usr/local/bin/mewos-play-startup-sound"
    echo "      (Login screen itself is silent; sound plays after sign-in.)"
  else
    fail "Startup sound could not be installed"
  fi
else
  fail "Startup sound skipped: files above are not in the repo yet"
fi

# 6. Computer name: mewos.
if command -v hostnamectl >/dev/null 2>&1; then
  if sudo hostnamectl set-hostname mewos; then
    pass "Computer name set to mewos"
  else
    fail "Computer name could not be set"
  fi
else
  fail "hostnamectl not found; computer name not changed"
fi
if [ -f /etc/hosts ]; then
  if sudo sed -i -E 's/^(127\.0\.1\.1[[:space:]]+).*/\1mewos/' /etc/hosts; then
    pass "Local name entry updated in /etc/hosts"
  else
    fail "Could not update /etc/hosts"
  fi
fi

# 7. Remove stock desktop icons (theirs, not ours).
removed=0
for f in "$HOME"/Desktop/*HOW-TO* "$HOME"/Desktop/*how-to* \
         "$HOME"/Desktop/*How-To* "$HOME"/Desktop/*Kubuntu* \
         "$HOME"/Desktop/*kubuntu* "$HOME"/Desktop/*Ubuntu*; do
  [ -e "$f" ] || continue
  if rm -f "$f"; then
    removed=$((removed + 1))
    echo "      Removed stock desktop icon: $f"
  fi
done
pass "Stock desktop icons removed: $removed"

# 8. Verify everything, exact counts.
echo ""
echo "Checking what is really installed:"
check() { # check <description> <test...>
  local desc="$1"; shift
  if "$@"; then pass "$desc"; else fail "$desc"; fi
}
check "Login theme present: /usr/share/sddm/themes/mewos/Main.qml" \
  test -f /usr/share/sddm/themes/mewos/Main.qml
check "Login theme selected in /etc/sddm.conf.d/mewos.conf" \
  grep -q "Current=mewos" /etc/sddm.conf.d/mewos.conf
check "Boot splash present: /usr/share/plymouth/themes/mewos/mewos.plymouth" \
  test -f /usr/share/plymouth/themes/mewos/mewos.plymouth
check "Wallpaper present: $WALL_MAIN" test -f "$WALL_MAIN"
check "Startup sound present: /usr/share/sounds/mewos/index.theme" \
  test -f /usr/share/sounds/mewos/index.theme
check "Computer name is mewos" test "$(hostname)" = "mewos"

echo ""
echo "Branding pass finished: $PASS passed, $FAIL failed, $((PASS + FAIL)) total."
if [ "$FAIL" -gt 0 ]; then
  echo "Some parts failed above, in plain words. Nothing was faked."
  echo "Missing binary files need uploading to the GitHub repo first."
fi
echo ""
echo "Now reboot to see the boot splash and login screen:"
echo "  sudo reboot"
