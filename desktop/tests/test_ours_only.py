import os, re, sys
ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "desktop"))
from mew_layout import LAYOUTS, apply_layout, current  # noqa

def read(p): return open(os.path.join(ROOT, p)).read()

def test_only_three_layouts_hybrid_default():
    assert list(LAYOUTS) == ["hybrid", "windows", "mac"]
    assert "default" in LAYOUTS["hybrid"]
    for n in LAYOUTS:
        js = read(f"desktop/layouts/{n}.js")
        assert "mew-launcher" in js and "automoto.desktop" in js

def test_unknown_layout_refused():
    ok, msg = apply_layout("kubuntu")
    assert not ok and "Only: Hybrid, Windows, Mac" in msg

def test_lock_screen_ours_no_stock():
    qml = read("branding/lockscreen/mewos/contents/lockscreen/LockScreen.qml")
    assert "MewOS by Mewlith" in qml and "wordmark" in qml
    assert not re.search(r"Kubuntu|Ubuntu|Dolphin", qml)

def test_ours_only_script_keys():
    s = read("vm-ours-only.sh")
    for key in ["kscreenlockerrc", "Theme=mewos", "SessionDir=/usr/share/mewos/sessions",
                "NoDisplay=true", "LockOnResume", "mewos-wallpaper-violet"]:
        assert key in s, key

def test_session_selector_hidden():
    qml = read("branding/sddm/mewos/Main.qml")
    assert re.search(r"id: sessionBox.*?visible: false", qml, re.S)

def test_start_favourites_ours_only():
    for n in LAYOUTS:
        js = read(f"desktop/layouts/{n}.js")
        favs = re.findall(r"applications:([a-z0-9.-]+\.desktop)", js)
        assert favs and all(f.startswith(("mew", "automoto")) for f in favs), favs
