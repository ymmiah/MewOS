#!/usr/bin/env python3
"""MewOS layouts: only Hybrid (default), Windows, Mac. Ours only."""
import json, os, subprocess, sys
LAYOUTS = {"hybrid": "Hybrid — Windows + Mac combined (default)",
           "windows": "Windows", "mac": "Mac"}
CONFIG = os.path.expanduser("~/.config/mewos/layout.json")
DIRS = [os.path.dirname(os.path.abspath(__file__)), "/opt/mewlith/files",
        os.path.expanduser("~/MewOS/desktop")]

def current():
    try:
        name = json.load(open(CONFIG)).get("layout", "hybrid")
    except Exception:
        name = "hybrid"
    return name if name in LAYOUTS else "hybrid"

def script_path(name):
    for d in DIRS:
        p = os.path.join(d, "layouts", name + ".js")
        if os.path.isfile(p):
            return p
    return None

def apply_layout(name):
    if name not in LAYOUTS:
        return False, f"Unknown layout '{name}'. Only: Hybrid, Windows, Mac."
    path = script_path(name)
    if not path:
        return False, f"Layout file missing: {name}.js"
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    json.dump({"layout": name}, open(CONFIG, "w"))
    js = open(path).read()
    for q in ("qdbus6", "qdbus"):
        try:
            r = subprocess.run([q, "org.kde.plasmashell", "/PlasmaShell",
                                "org.kde.PlasmaShell.evaluateScript", js],
                               capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                return True, f"Layout in use: {LAYOUTS[name]}"
        except Exception:
            pass
    return False, (f"Layout saved as {LAYOUTS[name]}; it applies at next "
                   "sign-in (desktop shell did not answer).")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        ok, msg = apply_layout(sys.argv[1].lower())
        print(msg); raise SystemExit(0 if ok else 1)
    print(current())
