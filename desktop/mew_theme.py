#!/usr/bin/env python3
"""MewOS central theme — one source of truth for every Mewlith app.

Reads, in order:
  1. ~/.config/mewos/theme.json      {"pack": "...", "accent": "#..."}
  2. central tokens.css              (/opt/mewlith/centre/tokens.css,
                                      ~/.config/mewos/tokens.css)
Packs: Midnight Line (default), Violet Glass, Mono Paw.
Changing theme.json restyles every app that watches it — no reinstall.
"""
import json
import os
import re
from pathlib import Path

PACKS = {
    "midnight-line": {
        "label": "Midnight Line", "bg": "#0D1117", "surface": "#141926",
        "surface2": "#1B2236", "text": "#F3F4F6", "dim": "#9CA3AF",
        "accent": "#8B5CF6", "border": "#3B2E63", "radius": 18,
        "kde_scheme": "MewOSMidnight", "media_pack": "Cinema",
        "media_theme": "Midnight",
        "wallpaper": "/usr/share/wallpapers/MewOS/mewos-wallpaper-violet.jpg",
    },
    "violet-glass": {
        "label": "Violet Glass", "bg": "#1B1035", "surface": "#2A1B4E",
        "surface2": "#372463", "text": "#F5F0FF", "dim": "#C4B5FD",
        "accent": "#A78BFA", "border": "#6D28D9", "radius": 24,
        "kde_scheme": "MewOSVioletGlass", "media_pack": "Cinema",
        "media_theme": "Violet",
        "wallpaper": "/usr/share/wallpapers/MewOS/mewos-wallpaper-city.jpg",
    },
    "mono-paw": {
        "label": "Mono Paw", "bg": "#111111", "surface": "#1C1C1C",
        "surface2": "#262626", "text": "#FAFAFA", "dim": "#A3A3A3",
        "accent": "#E5E5E5", "border": "#404040", "radius": 10,
        "kde_scheme": "MewOSMonoPaw", "media_pack": "Minimal",
        "media_theme": "Midnight",
        "wallpaper": "/usr/share/wallpapers/MewOS/mewos-wallpaper-violet-logo.jpg",
    },
}
DEFAULT_PACK = "midnight-line"


def config_dir():
    return Path(os.environ.get("MEWOS_CONFIG_DIR",
                               Path.home() / ".config" / "mewos"))


def theme_file():
    return config_dir() / "theme.json"


def token_files():
    return [config_dir() / "tokens.css",
            Path("/opt/mewlith/centre/tokens.css")]


def parse_tokens(text):
    """--mew-name:#hex pairs from central tokens.css."""
    return {m.group(1): m.group(2)
            for m in re.finditer(r"--mew-([\w-]+)\s*:\s*(#[0-9a-fA-F]{6})", text)}


def load_theme():
    pack_name, accent = DEFAULT_PACK, None
    try:
        data = json.loads(theme_file().read_text())
        if data.get("pack") in PACKS:
            pack_name = data["pack"]
        if re.fullmatch(r"#[0-9a-fA-F]{6}", str(data.get("accent", ""))):
            accent = data["accent"]
    except Exception:
        pass
    theme = dict(PACKS[pack_name])
    theme["pack"] = pack_name
    # Central tokens override the pack accent/background when present,
    # but only for the default pack so pack switching stays visible.
    if pack_name == DEFAULT_PACK:
        for path in token_files():
            try:
                tokens = parse_tokens(path.read_text())
            except Exception:
                continue
            if "accent" in tokens:
                theme["accent"] = tokens["accent"]
            if "midnight" in tokens:
                theme["bg"] = tokens["midnight"]
            break
    if accent:
        theme["accent"] = accent
    return theme


def save_theme(pack, accent=None):
    if pack not in PACKS:
        raise ValueError(f"Unknown theme pack: {pack}")
    config_dir().mkdir(parents=True, exist_ok=True)
    data = {"pack": pack}
    if accent:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
            raise ValueError(f"Bad accent colour: {accent}")
        data["accent"] = accent
    theme_file().write_text(json.dumps(data, indent=2) + "\n")
    return load_theme()


def stylesheet(theme=None):
    t = theme or load_theme()
    r = t["radius"]
    return f"""
    QWidget {{ background:{t['bg']}; color:{t['text']}; font-size:17px; }}
    QMainWindow, QDialog {{ background:{t['bg']}; }}
    QListWidget, QTreeWidget, QTableWidget {{
        background:{t['surface']}; border:1px solid {t['border']};
        border-radius:{r}px; padding:8px; outline:none; }}
    QListWidget::item, QTreeWidget::item {{ padding:10px; border-radius:12px; }}
    QListWidget::item:selected, QTreeWidget::item:selected {{
        background:{t['accent']}; color:#FFFFFF; }}
    QLineEdit {{ background:{t['surface']}; border:2px solid {t['border']};
        border-radius:{r}px; padding:12px 16px; color:{t['text']}; }}
    QLineEdit:focus {{ border-color:{t['accent']}; }}
    QPushButton {{ background:{t['surface2']}; color:{t['text']};
        border:1px solid {t['border']}; border-radius:{r}px; padding:10px 18px; }}
    QPushButton:hover {{ border-color:{t['accent']}; }}
    QPushButton#primary {{ background:{t['accent']}; color:#FFFFFF; font-weight:bold; }}
    QMenu {{ background:{t['surface']}; color:{t['text']};
        border:1px solid {t['border']}; border-radius:14px; padding:8px; }}
    QMenu::item {{ padding:10px 22px; border-radius:10px; }}
    QMenu::item:selected {{ background:{t['accent']}; color:#FFFFFF; }}
    QLabel#title {{ font-size:30px; font-weight:bold; }}
    QLabel#dim {{ color:{t['dim']}; }}
    QHeaderView::section {{ background:{t['surface2']}; color:{t['text']};
        border:none; padding:10px; }}
    QScrollBar:vertical {{ background:transparent; width:6px; margin:4px 2px; }}
    QScrollBar::handle:vertical {{ background:{t['border']}; border-radius:3px; min-height:32px; }}
    QScrollBar::handle:vertical:hover {{ background:{t['accent']}; }}
    QScrollBar:horizontal {{ background:transparent; height:6px; margin:2px 4px; }}
    QScrollBar::handle:horizontal {{ background:{t['border']}; border-radius:3px; min-width:32px; }}
    QScrollBar::handle:horizontal:hover {{ background:{t['accent']}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width:0; height:0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background:transparent; }}
    """


def watch_paths():
    return [str(theme_file())] + [str(p) for p in token_files()]


def show_error_window(title, message):
    """Visible error, never silent: dock entries use Terminal=false, so a
    printed message is a click that shows nothing. Stdlib only, so this
    works when PySide6 itself is the thing that is broken."""
    import shutil
    import subprocess
    print(f"{title}: {message}")
    for cmd in (["kdialog", "--title", title, "--error", message],
                ["zenity", "--error", f"--title={title}",
                 f"--text={message}", "--width=520"]):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, timeout=120)
                return True
            except Exception:
                pass
    return False
