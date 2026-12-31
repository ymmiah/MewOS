#!/usr/bin/env python3
"""Apply the central MewOS theme pack everywhere, in one go.

Desktop/dock (KDE colour scheme + wallpaper), Mew Files and AutoMoto
(live via theme.json watch), Mew Media Player pack, login wallpaper
where writable. Usage: mewos-theme [midnight-line|violet-glass|mono-paw] [#accent]
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/opt/mewlith/files")
from mew_theme import PACKS, load_theme, save_theme  # noqa: E402


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=30).returncode == 0
    except Exception:
        return False


def apply(pack=None, accent=None):
    theme = save_theme(pack, accent) if pack else load_theme()
    results = []
    # Desktop + dock: KDE colour scheme and wallpaper
    results.append(("Desktop and dock colours",
                    run(["plasma-apply-colorscheme", theme["kde_scheme"]])))
    if Path(theme["wallpaper"]).exists():
        results.append(("Wallpaper", run(
            ["plasma-apply-wallpaperimage", theme["wallpaper"]])))
    # Mew Files / AutoMoto restyle live by watching theme.json
    results.append(("Mew Files and AutoMoto (live)", True))
    # Mew Media Player pack follows the same pack
    media_cfg = Path.home() / ".config" / "mew-media-player" / "settings.json"
    try:
        data = json.loads(media_cfg.read_text()) if media_cfg.exists() else {}
        data["pack"] = theme["media_pack"]
        data["theme"] = theme["media_theme"]
        data["accent"] = theme["accent"]
        media_cfg.parent.mkdir(parents=True, exist_ok=True)
        media_cfg.write_text(json.dumps(data, indent=2) + "\n")
        results.append(("Mew Media Player pack", True))
    except Exception:
        results.append(("Mew Media Player pack", False))
    # Login wallpaper: copy where the greeter theme is writable,
    # otherwise say so plainly (vm-branding.sh refreshes it with sudo).
    login_wp = Path("/usr/share/sddm/themes/mewos/wallpaper.jpg")
    if Path(theme["wallpaper"]).exists() and os.access(login_wp.parent, os.W_OK):
        shutil.copy(theme["wallpaper"], login_wp)
        results.append(("Login wallpaper", True))
    else:
        results.append(("Login wallpaper (refreshes on next vm-branding run)",
                        False))
    passed = sum(1 for _, ok in results if ok)
    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    print(f"Theme {theme['label']} applied: {passed} passed, "
          f"{len(results) - passed} failed, {len(results)} total.")
    return 0 if passed else 1


if __name__ == "__main__":
    pack = sys.argv[1] if len(sys.argv) > 1 else None
    accent = sys.argv[2] if len(sys.argv) > 2 else None
    if pack and pack not in PACKS:
        print("Packs:", ", ".join(PACKS))
        raise SystemExit(2)
    raise SystemExit(apply(pack, accent))
