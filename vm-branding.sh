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

# 2. Login screen theme.
SDDM_SRC="branding/sddm/mewos"
if need_files "$SDDM_SRC/Main.qml" "$SDDM_SRC/metadata.desktop" \
              "$SDDM_SRC/theme.conf" "$SDDM_SRC/cat.png" \
              "$SDDM_SRC/wallpaper.jpg" "$SDDM_SRC/wordmark.png"; then
  if sudo install -d /usr/share/sddm/themes/mewos \
     && sudo cp "$SDDM_SRC"/* /usr/share/sddm/themes/mewos/ \
     && sudo install -d /etc/sddm.conf.d \
     && printf '[Theme]\nCurrent=mewos\n' | sudo tee /etc/sddm.conf.d/mewos.conf >/dev/null; then
    pass "Login screen theme installed and set: MewOS"
  else
    fail "Login screen theme could not be installed"
  fi
else
  fail "Login screen theme skipped: files above are not in the repo yet"
fi

# 2b. Login session name: Mew Combined, no third-party naming visible.
# Copy the existing desktop session entry, keeping its exact Exec/TryExec,
# but present it as ours. The login theme also maps any stock session
# name to Mew Combined, so nothing third-party shows in the selector.
make_mew_session() { # make_mew_session <source.desktop> <dest.desktop> <display name>
  local src="$1" dest="$2" display_name="$3" exec_line tryexec_line existing
  # No duplicate: if another session already carries our name, keep only it.
  for existing in "$(dirname "$dest")"/*.desktop; do
    [ -f "$existing" ] || continue
    [ "$existing" = "$dest" ] && continue
    if grep -qx "Name=$display_name" "$existing"; then
      pass "Login session already present: $display_name ($existing); no duplicate created"
      return 0
    fi
  done
  exec_line="$(grep -m1 '^Exec=' "$src" || true)"
  tryexec_line="$(grep -m1 '^TryExec=' "$src" || true)"
  if [ -z "$exec_line" ]; then
    fail "Session entry $src has no Exec line; Mew Combined not created from it"
    return 1
  fi
  if sudo install -d "$(dirname "$dest")" && {
       printf '[Desktop Entry]\n'
       printf 'Type=Application\n'
       printf 'Name=%s\n' "$display_name"
       printf 'Comment=MewOS by Mewlith\n'
       printf '%s\n' "$exec_line"
       if [ -n "$tryexec_line" ]; then printf '%s\n' "$tryexec_line"; fi
       printf 'DesktopNames=MewOS\n'
       printf 'X-MewOS-Session=true\n'
     } | sudo tee "$dest" >/dev/null; then
    pass "Login session created: $display_name ($dest)"
    return 0
  fi
  fail "Login session could not be created: $dest"
  return 1
}

WAYLAND_SRC=""
for candidate in /usr/share/wayland-sessions/plasma.desktop \
                 /usr/share/wayland-sessions/*.desktop; do
  case "$candidate" in */mewos.desktop) continue;; esac
  if [ -f "$candidate" ]; then WAYLAND_SRC="$candidate"; break; fi
done
if [ -n "$WAYLAND_SRC" ]; then
  make_mew_session "$WAYLAND_SRC" \
    /usr/share/wayland-sessions/mewos.desktop "Mew Combined" || true
else
  fail "No Wayland session entry found; Mew Combined session not created"
fi

X11_SRC=""
for candidate in /usr/share/xsessions/plasma.desktop \
                 /usr/share/xsessions/plasmax11.desktop \
                 /usr/share/xsessions/*.desktop; do
  case "$candidate" in */mewos.desktop) continue;; esac
  if [ -f "$candidate" ]; then X11_SRC="$candidate"; break; fi
done
if [ -n "$X11_SRC" ]; then
  make_mew_session "$X11_SRC" \
    /usr/share/xsessions/mewos.desktop "Mew Combined (X11)" || true
else
  echo "      No X11 session entry present; skipping Mew Combined (X11)."
fi

# Default session in login config: only set the autologin session if
# autologin is already configured with a user. Never enable autologin.
AUTOLOGIN_USER=""
for conf in /etc/sddm.conf /etc/sddm.conf.d/*.conf; do
  [ -f "$conf" ] || continue
  [ "$conf" = "/etc/sddm.conf.d/mewos.conf" ] && continue
  found_user="$(sed -n 's/^[[:space:]]*User[[:space:]]*=[[:space:]]*//p' "$conf" | head -n1)"
  if [ -n "$found_user" ]; then AUTOLOGIN_USER="$found_user"; break; fi
done
if sudo install -d /etc/sddm.conf.d; then
  if [ -n "$AUTOLOGIN_USER" ]; then
    if printf '[Theme]\nCurrent=mewos\n\n[Autologin]\nSession=mewos\n' \
         | sudo tee /etc/sddm.conf.d/mewos.conf >/dev/null; then
      pass "Default login session set to Mew Combined (autologin already on)"
    else
      fail "Default login session could not be set"
    fi
  else
    if printf '[Theme]\nCurrent=mewos\n' \
         | sudo tee /etc/sddm.conf.d/mewos.conf >/dev/null; then
      pass "Login theme set; autologin left off, Mew Combined is selectable"
    else
      fail "Login theme config could not be written"
    fi
  fi
fi

# 2c. Post-login splash: ours, no third-party text.
SPLASH_SRC="branding/splash/mewos"
if need_files "$SPLASH_SRC/metadata.json" \
              "$SPLASH_SRC/contents/splash/Splash.qml"; then
  if sudo install -d /usr/share/plasma/look-and-feel/mewos/contents/splash \
     && sudo cp "$SPLASH_SRC/metadata.json" /usr/share/plasma/look-and-feel/mewos/ \
     && sudo cp "$SPLASH_SRC/contents/splash/Splash.qml" \
          /usr/share/plasma/look-and-feel/mewos/contents/splash/ \
     && install -d "$HOME/.local/share/plasma/look-and-feel/mewos/contents/splash" \
     && cp "$SPLASH_SRC/metadata.json" "$HOME/.local/share/plasma/look-and-feel/mewos/" \
     && cp "$SPLASH_SRC/contents/splash/Splash.qml" \
          "$HOME/.local/share/plasma/look-and-feel/mewos/contents/splash/"; then
    pass "Post-login splash installed: MewOS"
    if command -v kwriteconfig6 >/dev/null 2>&1; then
      kwriteconfig6 --file ksplashrc --group KSplash --key Theme mewos \
        && pass "Post-login splash set to MewOS (ksplashrc Theme=mewos)" \
        || fail "Post-login splash could not be set in ksplashrc"
    elif command -v kwriteconfig5 >/dev/null 2>&1; then
      kwriteconfig5 --file ksplashrc --group KSplash --key Theme mewos \
        && pass "Post-login splash set to MewOS (ksplashrc Theme=mewos)" \
        || fail "Post-login splash could not be set in ksplashrc"
    else
      install -d "$HOME/.config" \
        && printf '[KSplash]\nTheme=mewos\n' > "$HOME/.config/ksplashrc" \
        && pass "Post-login splash set to MewOS (ksplashrc Theme=mewos)" \
        || fail "Post-login splash could not be set in ksplashrc"
    fi
    sudo install -d /etc/xdg \
      && printf '[KSplash]\nTheme=mewos\n' | sudo tee /etc/xdg/ksplashrc >/dev/null \
      && pass "Post-login splash default set for all users" \
      || fail "Post-login splash system default could not be set"
  else
    fail "Post-login splash could not be installed"
  fi
else
  fail "Post-login splash skipped: files above are missing"
fi

# 3. Boot splash theme.
PLY_SRC="branding/plymouth/mewos"
if need_files "$PLY_SRC/mewos.plymouth" "$PLY_SRC/mewos.script" \
              "$PLY_SRC/cat-open.png" "$PLY_SRC/cat-blink.png" \
              "$PLY_SRC/fill.png" \
              "$PLY_SRC/track.png" "$PLY_SRC/wordmark.png"; then
  if sudo install -d /usr/share/plymouth/themes/mewos \
     && sudo cp "$PLY_SRC/mewos.plymouth" "$PLY_SRC/mewos.script" \
                "$PLY_SRC/cat-open.png" "$PLY_SRC/cat-blink.png" \
                "$PLY_SRC/fill.png" "$PLY_SRC/track.png" \
                "$PLY_SRC/wordmark.png" /usr/share/plymouth/themes/mewos/ \
     && sudo rm -f /usr/share/plymouth/themes/mewos/dot.png; then
    pass "Boot splash files installed: MewOS"
    # Register with update-alternatives first, then set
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
    # One boot sequence only: quiet + splash, no text stage before ours.
    if [ -f /etc/default/grub ] && ! grep -q 'GRUB_CMDLINE_LINUX_DEFAULT=.*splash' /etc/default/grub; then
      sudo sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"/' /etc/default/grub \
        && sudo update-grub >/dev/null 2>&1 || true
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
      fail "Desktop wallpaper could not be set with the wallpaper tool"
    fi
  else
    fail "Wallpaper tool not available; wallpaper file is installed, set it in Settings"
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
# By filename, whatever the extension or exact case.
for f in "$HOME"/Desktop/*HOW-TO* "$HOME"/Desktop/*how-to* \
         "$HOME"/Desktop/*How-To* "$HOME"/Desktop/*Kubuntu* \
         "$HOME"/Desktop/*kubuntu* "$HOME"/Desktop/*Ubuntu* \
         "$HOME"/Desktop/*ubuntu*; do
  [ -e "$f" ] || continue
  if rm -f "$f"; then
    removed=$((removed + 1))
    echo "      Removed stock desktop icon: $f"
  fi
done
# By the Name shown on the desktop, inside each .desktop file. This is
# the reliable route: the file itself may have an unrelated filename.
for f in "$HOME"/Desktop/*.desktop; do
  [ -f "$f" ] || continue
  if grep -qiE '^Name(\[[^]]+\])?=[[:space:]]*(HOW-TO|Kubuntu|Ubuntu)' "$f" \
     || grep -qiE '^(Comment|GenericName)(\[[^]]+\])?=.*(HOW-TO Guides|Kubuntu|Ubuntu)' "$f"; then
    if rm -f "$f"; then
      removed=$((removed + 1))
      echo "      Removed stock desktop icon by its shown name: $f"
    fi
  fi
done
pass "Stock desktop icons removed: $removed"
remaining_stock=0
for f in "$HOME"/Desktop/*.desktop; do
  [ -f "$f" ] || continue
  if grep -qiE '^Name(\[[^]]+\])?=[[:space:]]*(HOW-TO|Kubuntu|Ubuntu)' "$f"; then
    remaining_stock=$((remaining_stock + 1))
    echo "      Still present: $f"
  fi
done
if [ "$remaining_stock" -eq 0 ]; then
  pass "Verified: no stock HOW-TO/Kubuntu/Ubuntu desktop icons remain"
else
  fail "Verified: $remaining_stock stock desktop icon(s) still remain"
fi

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
check "Login session present: Mew Combined" \
  grep -q "^Name=Mew Combined$" /usr/share/wayland-sessions/mewos.desktop
check "Post-login splash present: MewOS" \
  test -f /usr/share/plasma/look-and-feel/mewos/contents/splash/Splash.qml
check "Post-login splash selected: ksplashrc Theme=mewos" \
  grep -q "^Theme=mewos$" "$HOME/.config/ksplashrc"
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
