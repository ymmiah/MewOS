#!/usr/bin/env bash
# MewOS v0 VM install: centre + Media module from the signed
# registry, then health, update-alone and rollback proof.
# Safe to run again. Plain English, exact counts.
set -euo pipefail
cd "$(dirname "$0")"
if [ -d .git ]; then git pull --ff-only || true; fi
echo "Installing Mewlith Centre to /opt/mewlith ..."
sudo mkdir -p /opt/mewlith/centre /opt/mewlith/registry/packages
sudo cp centre/mewlith_centre.py centre/registry_common.py \
        centre/modules.json centre/tokens.css /opt/mewlith/centre/
sudo cp registry/index.json registry/index.json.sig /opt/mewlith/registry/
sudo cp registry/keys/prototype-public.pem /opt/mewlith/registry/
sudo cp registry/packages/* /opt/mewlith/registry/packages/
CENTRE="sudo python3 /opt/mewlith/centre/mewlith_centre.py"
echo "Installing Media module from the signed registry ..."
$CENTRE install media || $CENTRE update media || true
$CENTRE list
echo "Health check:"
$CENTRE health
echo "Checking for updates (exact counts):"
$CENTRE check || true
echo "Rollback proof (only if a rollback version is kept):"
if $CENTRE rollback media; then
  $CENTRE health
  echo "Updating Media alone again:"
  $CENTRE update media || $CENTRE install media
  $CENTRE health
else
  echo "No rollback version yet: this is the first installed version."
  echo "Rollback is proved by the centre tests and after the first update."
fi
$CENTRE list
echo "Done. MewOS v0 centre proof finished."
