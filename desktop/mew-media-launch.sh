#!/usr/bin/env bash
# Launch installed Media module visibly; errors show a window, never silent.
LOG="${XDG_CACHE_HOME:-$HOME/.cache}/mewos-launch.log"; mkdir -p "$(dirname "$LOG")"
for d in /opt/mewlith/modules/media/*/ "$HOME/.local/share/mewlith/modules/media/"*/; do
  [ -f "$d/mew_media_player/__main__.py" ] || continue
  if [ "${1:-}" = "--check" ]; then echo "media module found: $d"; exit 0; fi
  cd "$d" && python3 -m mew_media_player >>"$LOG" 2>&1
  code=$?
  [ "$code" -eq 0 ] && exit 0
  exec /usr/local/bin/mewos-coming "Mew Media Player could not start (code $code). Log: $LOG"
done
[ "${1:-}" = "--check" ] && { echo "media module not installed"; exit 1; }
exec /usr/local/bin/mewos-coming "Mew Media Player"
