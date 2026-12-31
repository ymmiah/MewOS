import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mew_files as mf
import mew_theme as mt


def test_list_sort_and_search(tmp_path):
    (tmp_path / "b.txt").write_text("x")
    (tmp_path / "Alpha").mkdir()
    (tmp_path / ".hidden").write_text("x")
    names = [e["name"] for e in mf.list_entries(tmp_path)]
    assert names == ["Alpha", "b.txt"]
    assert [e["name"] for e in mf.list_entries(tmp_path, query="alp")] == ["Alpha"]
    assert ".hidden" in [e["name"] for e in
                         mf.list_entries(tmp_path, show_hidden=True)]


def test_new_folder_rename_trash(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    folder = mf.new_folder(tmp_path, "Docs")
    assert folder.is_dir()
    renamed = mf.rename(folder, "Papers")
    assert renamed.name == "Papers" and renamed.is_dir()
    dest = mf.move_to_trash(renamed)
    assert dest.exists() and not renamed.exists()
    assert (tmp_path / "data/Trash/info" / (dest.name + ".trashinfo")).exists()


def test_bad_names_refused(tmp_path):
    for fn in (lambda: mf.new_folder(tmp_path, "  "),
               lambda: mf.new_folder(tmp_path, "a/b")):
        try:
            fn(); assert False
        except ValueError:
            pass


def test_human_size_and_properties(tmp_path):
    f = tmp_path / "a.bin"; f.write_bytes(b"x" * 2048)
    assert mf.human_size(2048) == "2.0 KB"
    props = mf.properties(f)
    assert props["Name"] == "a.bin" and props["Size"] == "2.0 KB"


def test_theme_packs_switch_live(tmp_path, monkeypatch):
    monkeypatch.setenv("MEWOS_CONFIG_DIR", str(tmp_path))
    assert mt.load_theme()["pack"] == "midnight-line"
    mt.save_theme("violet-glass")
    theme = mt.load_theme()
    assert theme["label"] == "Violet Glass"
    assert theme["kde_scheme"] == "MewOSVioletGlass"
    assert theme["accent"] in mt.stylesheet(theme)
    mt.save_theme("mono-paw", accent="#FF8800")
    theme = mt.load_theme()
    assert theme["label"] == "Mono Paw" and theme["accent"] == "#FF8800"
    assert "#FF8800" in mt.stylesheet(theme)


def test_theme_bad_pack_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("MEWOS_CONFIG_DIR", str(tmp_path))
    try:
        mt.save_theme("nope"); assert False
    except ValueError:
        pass


def test_tokens_parse():
    tokens = mt.parse_tokens(":root{--mew-accent:#123abc;--mew-midnight:#0d1117}")
    assert tokens == {"accent": "#123abc", "midnight": "#0d1117"}


def test_all_packs_complete():
    for pack in mt.PACKS.values():
        for key in ("label", "bg", "surface", "text", "accent",
                    "kde_scheme", "media_pack", "wallpaper"):
            assert pack[key]
