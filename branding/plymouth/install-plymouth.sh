#!/bin/sh
# Run INSIDE the MewOS VM as root. Not for the host.
set -eu
SRC="$(dirname "$0")/mewos"
install -d /usr/share/plymouth/themes/mewos
cp "$SRC"/mewos.plymouth "$SRC"/mewos.script "$SRC"/*.png /usr/share/plymouth/themes/mewos/
plymouth-set-default-theme mewos
update-initramfs -u
echo "MewOS Plymouth theme set. Reboot to see the animated cat."
