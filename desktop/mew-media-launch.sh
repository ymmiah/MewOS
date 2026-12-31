#!/usr/bin/env bash
# Launch installed Media module, else plain message.
for d in /opt/mewlith/modules/media/*/ /opt/mewlith/media/*/ "$HOME/.local/share/mewlith/modules/media/"*/; do
  [ -d "$d" ] || continue
  if [ -f "$d/mew_media_player/__main__.py" ]; then
    cd "$d" && exec python3 -m mew_media_player
  fi
done
exec "$(dirname "$0")/mewos-coming.sh" "Mew Media Player"
