"""Every tool has a launcher shortcut; AutoMoto controls them all."""
import sys
from pathlib import Path

DESKTOP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESKTOP))
import automoto_core as core  # noqa: E402


def test_every_tool_has_entry_and_icon():
    for tool_id, name, entry, _what in core.TOOLS:
        f = DESKTOP / "apps" / entry
        assert f.exists(), f"{name} missing launcher entry {entry}"
        text = f.read_text()
        assert f"Name={name}" in text
        assert "Exec=/usr/local/bin/" in text
        assert "Terminal=false" in text
        icon = [l[5:] for l in text.splitlines()
                if l.startswith("Icon=")][0]
        assert (DESKTOP / "icons" / f"{icon}.svg").exists(), icon


def test_all_fourteen_tools_present():
    assert core.TOOL_IDS == [
        "documents", "visual", "developer", "files", "file-search",
        "mewpaw", "web-search", "chat", "media", "automoto",
        "settings", "backup", "updates", "welcome"]


def test_voice_off_by_default(tmp_path):
    cfg = tmp_path / "automoto.json"
    assert core.voice_enabled(cfg) is False
    assert core.set_voice(True, cfg) is True
    assert core.voice_enabled(cfg) is True


def test_approval_gate():
    for q in ("send this email", "pay the bill", "delete that file",
              "publish the website", "install this update",
              "restart the computer"):
        assert core.needs_approval(q), q
        assert core.classify_command(q)[0] == "approval"
    assert core.needs_approval("find my invoice file") is None


def test_classify_tasks():
    assert core.classify_command("find file invoice.pdf") == \
        ("file-search", "invoice.pdf")
    assert core.classify_command("search the web for mewlith") == \
        ("web-search", "mewlith")
    assert core.classify_command("open Mew Files") == \
        ("open-tool", "files")
    assert core.classify_command("build an app") == \
        ("open-tool", "developer")
    assert core.classify_command("make a video") == \
        ("open-tool", "visual")
    assert core.classify_command("hello there")[0] == "chat"
    assert core.classify_command("  ")[0] == "empty"


def test_find_files(tmp_path):
    (tmp_path / "Invoice-2026.pdf").write_text("x")
    (tmp_path / "photo.png").write_text("x")
    hits = core.find_files("invoice", roots=[tmp_path])
    assert len(hits) == 1 and hits[0].endswith("Invoice-2026.pdf")


def test_activity_log_plain_english(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    core.log_activity("File search", "invoice",
                      "nothing changed, no undo needed")
    lines = core.read_activity()
    assert len(lines) == 1
    assert "File search: invoice" in lines[0]
    assert "Undo:" in lines[0]


def test_web_search_url():
    assert core.web_search_url("mew os") == \
        "https://duckduckgo.com/?q=mew+os"
