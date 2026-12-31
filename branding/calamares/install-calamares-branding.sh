#!/bin/sh
# Run INSIDE the MewOS VM / ISO build root as root. Not for the host.
set -eu
SRC="$(dirname "$0")/mewos"
install -d /etc/calamares/branding/mewos
cp "$SRC"/* /etc/calamares/branding/mewos/
echo "Set branding: mewos in /etc/calamares/settings.conf, then run the installer."
# Link buttons: merge welcome-links.conf keys into
# /etc/calamares/modules/welcome.conf (showSupportUrl,
# showKnownIssuesUrl, showReleaseNotesUrl, showDonateUrl).
echo "Merge welcome-links.conf into /etc/calamares/modules/welcome.conf"
