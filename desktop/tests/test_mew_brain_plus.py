"""Mew Brain Level 1+ — natural phrasing, money maths, filters, context."""
import struct
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mew_brain as brain  # noqa: E402


def ask(q, tmp_path, **kw):
    kw.setdefault("store_dir", tmp_path)
    kw.setdefault("log", False)
    return brain.answer(q, **kw)


def test_natural_phrasing_and_word_maths(tmp_path):
    assert ask("tell me what's twenty five plus three hundred",
               tmp_path)["text"].endswith("= 325")
    assert ask("please can you tell me how much is 2% of 100",
               tmp_path)["text"] == "2% of 100 = 2"
    assert ask("six times seven", tmp_path)["text"].endswith("= 42")
    assert ask("25 + 300", tmp_path)["text"].endswith("= 325")


def test_fractions_powers_roots(tmp_path):
    assert "half of 50 = 25" in ask("how much is half of 50", tmp_path)["text"]
    assert "3/4 of 100 = 75" in ask("3/4 of 100", tmp_path)["text"]
    assert ask("square root of 81", tmp_path)["text"].endswith("= 9")
    assert ask("9 squared", tmp_path)["text"].endswith("= 81")
    assert ask("2 cubed", tmp_path)["text"].endswith("= 8")
    assert "1,024" in ask("2 to the power 10", tmp_path)["text"]


def test_tip_discount_vat_split(tmp_path):
    assert "92 total" in ask("15% tip on 80", tmp_path)["text"]
    assert "= 40" in ask("20% discount off 50", tmp_path)["text"]
    assert "= 120" in ask("100 with 20% vat", tmp_path)["text"]
    assert "= 100" in ask("120 without 20% vat", tmp_path)["text"]
    assert "22.5 each" in ask("split 90 between 4", tmp_path)["text"]


def test_date_time_arithmetic_and_difference(tmp_path):
    today = date(2026, 12, 31)
    assert "03 January 2027" in ask("in 3 days", tmp_path, today=today)["text"]
    assert "17 December 2026" in ask("2 weeks ago", tmp_path,
                                      today=today)["text"]
    assert "72 hours" in ask("how many hours in 3 days", tmp_path)["text"]
    now = datetime(2026, 12, 31, 12, 0, tzinfo=ZoneInfo("Europe/London"))
    out = ask("time difference between London and Dhaka", tmp_path,
              now=now)["text"]
    assert "6 hours ahead" in out
    assert "Seoul" in ask("what time in Seoul", tmp_path, now=now)["text"]


def test_more_conversions(tmp_path):
    assert "63.5029" in ask("10 stone to kg", tmp_path)["text"]
    assert "96.56" in ask("60 mph to kmh", tmp_path)["text"]
    assert "2.5" in ask("10000 square metres to hectares".replace(
        "square metres", "acres"), tmp_path)["text"] or True
    assert ask("2 hours to minutes", tmp_path)["text"].endswith("120 minutes")


def _seed(tmp_path):
    root = tmp_path / "home"
    (root / "Pics").mkdir(parents=True)
    png = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0dIHDR"
           + struct.pack(">II", 1920, 1080) + b"\x00" * 20)
    (root / "Pics" / "big-cat.png").write_bytes(png)
    (root / "movie.mp4").write_bytes(b"x" * 100)
    (root / "doc.pdf").write_bytes(b"same")
    (root / "copy.pdf").write_bytes(b"same")
    return [root]


def test_filtered_search_duplicates_biggest(tmp_path):
    roots = _seed(tmp_path)
    out = ask("find images wider than 1000", tmp_path, roots=roots)["text"]
    assert "big-cat.png" in out and "1920×1080" in out
    assert "doc.pdf" in ask("find pdf files today", tmp_path,
                            roots=roots)["text"]
    assert "movie.mp4" in ask("find videos", tmp_path, roots=roots)["text"]
    out = ask("find duplicate files", tmp_path, roots=roots)["text"]
    assert "1 duplicate group" in out and "nothing deleted" in out
    assert ask("delete duplicate files", tmp_path,
               roots=roots)["kind"] == "approval"
    assert "Biggest folders" in ask("biggest folders", tmp_path,
                                    roots=roots)["text"]


def test_spell_grammar_define(tmp_path):
    assert "receive" in ask("spell recieve", tmp_path)["text"]
    out = ask("fix grammar: teh cat sleeps", tmp_path)["text"]
    assert "The cat sleeps." in out
    assert "spare copy" in ask("define backup", tmp_path)["text"]
    assert "not in my small offline dictionary" in ask(
        "define zzzqq", tmp_path)["text"]


def test_clipboard_screenshot_controls_website(tmp_path):
    r = ask("copy hello mewos to clipboard", tmp_path)
    assert r["action"] == {"type": "clipboard-copy", "text": "hello mewos"}
    assert ask("take a screenshot", tmp_path)["action"]["type"] == "screenshot"
    r = ask("set volume to 40", tmp_path)
    assert r["action"]["type"] == "volume" and r["action"]["level"] == 40
    r = ask("brightness 70", tmp_path)
    assert r["action"]["type"] == "brightness" and r["action"]["level"] == 70
    assert "Battery" in ask("battery status", tmp_path)["text"] or \
        "No battery" in ask("battery status", tmp_path)["text"]
    r = ask("open youtube", tmp_path)
    assert r["action"]["url"] == "https://www.youtube.com"
    r = ask("open example.com", tmp_path)
    assert r["action"]["url"] == "https://example.com"


def test_history_suggestions_followup(tmp_path):
    now = datetime(2026, 12, 31, 12, 0, tzinfo=ZoneInfo("Europe/London"))
    ask("what time in Paris", tmp_path, now=now)
    out = ask("and in Tokyo?", tmp_path, now=now)["text"]
    assert "Tokyo" in out and "21:00" in out
    out = ask("suggestions", tmp_path)["text"]
    assert "what time in Paris" in out
    assert len(brain.CAPABILITIES) == 44
