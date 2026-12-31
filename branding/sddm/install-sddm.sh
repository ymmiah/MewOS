#!/bin/sh
# Run INSIDE the MewOS VM as root. Not for the host.
set -eu
SRC="$(dirname "$0")/mewos"
install -d /usr/share/sddm/themes/mewos
cp "$SRC"/* /usr/share/sddm/themes/mewos/
install -d /etc/sddm.conf.d
printf '[Theme]\nCurrent=mewos\n' > /etc/sddm.conf.d/mewos.conf
echo "MewOS login theme set. Log out or reboot to see it."
