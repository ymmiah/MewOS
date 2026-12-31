#!/usr/bin/env bash
# Honest placeholder for Mewlith modules not installed yet.
NAME="${1:-This Mewlith app}"
MSG="$NAME is coming as its own Mewlith module. It will install and update alone from the signed registry. Nothing is faked."
if command -v kdialog >/dev/null; then kdialog --title "MewOS by Mewlith" --msgbox "$MSG";
elif command -v notify-send >/dev/null; then notify-send "MewOS by Mewlith" "$MSG";
else echo "$MSG"; fi
