#!/bin/sh
# Install MewOS startup sound inside the VM (run there, not on host).
# Usage: sudo sh install-startup-sound.sh [path-to-startup-sound-folder]
set -eu
SRC="${1:-$(dirname "$0")}"

# 1. Sound theme (freedesktop) — startup/login/shutdown + variants
mkdir -p /usr/share/sounds/mewos/stereo
cp "$SRC/sound-theme/mewos/index.theme" /usr/share/sounds/mewos/
cp "$SRC/sound-theme/mewos/stereo/"*.ogg /usr/share/sounds/mewos/stereo/

# 2. Player + autostart entry (plays once at login)
install -m 755 "$SRC/autostart/mewos-play-startup-sound" /usr/local/bin/
mkdir -p /etc/xdg/autostart
cp "$SRC/autostart/mewos-startup-sound.desktop" /etc/xdg/autostart/

# 3. Default user choice (user can change in Settings > Sound > Startup)
mkdir -p /etc/skel/.config/mewos
cat > /etc/skel/.config/mewos/sound.conf <<'CONF'
ENABLED=1
VARIANT=mew-chime
VOLUME=80
CONF

echo "MewOS startup sound installed."
echo "Test now:  /usr/local/bin/mewos-play-startup-sound"
echo "Login-screen hook: add sddm/sound-hook.qml to the SDDM theme Main.qml."
echo "Rollback: remove /usr/share/sounds/mewos, /etc/xdg/autostart/mewos-startup-sound.desktop, /usr/local/bin/mewos-play-startup-sound"
