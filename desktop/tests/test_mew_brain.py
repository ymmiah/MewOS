"""Mew Brain Level 1 — every one of the 24 capabilities, exact."""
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


def test_01_calculation(tmp_path):
    assert ask("what is 12 * 8 + 4", tmp_path)["text"].endswith("= 100")
    assert ask("100 / 4", tmp_path)["text"].endswith("= 25")


def test_02_percent(tmp_path):
    assert ask("2% of 100", tmp_path)["text"] == "2% of 100 = 2"
    assert "25%" in ask("50 is what percent of 200", tmp_path)["text"]


def test_03_world_clock_dhaka(tmp_path):
    now = datetime(2026, 12, 31, 12, 0, tzinfo=ZoneInfo("Europe/London"))
    out = ask("what time in Dhaka", tmp_path, now=now)["text"]
    assert "Asia/Dhaka" in out and "18:00" in out
    assert "do not know" in ask("time in Atlantis", tmp_path)["text"]


def test_04_dates_age(tmp_path):
    today = date(2026, 12, 31)
    assert "age 26" in ask("born on 1 January 2000", tmp_path,
                           today=today)["text"]
    assert "31 days" in ask(
        "days between 1 January 2026 and 1 February 2026",
        tmp_path, today=today)["text"]


def test_05_conversions(tmp_path):
    assert "6.21371" in ask("10 km to miles", tmp_path)["text"]
    assert ask("100 c to f", tmp_path)["text"].endswith("212°F")


def test_06_currency_labelled_internet(tmp_path):
    r = ask("100 gbp to bdt", tmp_path)
    assert r["kind"] == "currency" and "internet" in r["text"]
    assert r["action"]["type"] == "open-url"


def _seed(tmp_path):
    (tmp_path / "Photos").mkdir()
    (tmp_path / "Photos" / "cat-holiday.jpg").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("the violet cat sleeps here")
    (tmp_path / "report.pdf").write_bytes(b"x")
    return [tmp_path]


def test_07_08_09_file_folder_image_search(tmp_path):
    roots = _seed(tmp_path)
    assert "report.pdf" in ask("find file report", tmp_path,
                               roots=roots)["text"]
    assert "Photos" in ask("find folder Photos", tmp_path,
                           roots=roots)["text"]
    out = ask("find image cat", tmp_path, roots=roots)["text"]
    assert "cat-holiday.jpg" in out and "report.pdf" not in out


def test_10_search_inside_text(tmp_path):
    roots = _seed(tmp_path)
    assert "notes.txt" in ask("search inside violet cat", tmp_path,
                              roots=roots)["text"]


def test_11_open_app(tmp_path):
    r = ask("open Mew Files", tmp_path)
    assert r["action"] == {"type": "open-tool", "tool": "files"}


def test_12_web_search_default_browser(tmp_path):
    r = ask("search the web for mewos", tmp_path)
    assert r["action"]["type"] == "open-url"
    assert "mewos" in r["action"]["url"]


def test_13_14_weather_news_internet_labelled(tmp_path):
    assert "internet" in ask("weather tomorrow", tmp_path)["text"]
    assert "never guess" in ask("latest news", tmp_path)["text"]


def test_15_16_reminders_notes_todo_stored(tmp_path):
    assert "saved" in ask("remind me to call home", tmp_path)["text"]
    assert "call home" in ask("my reminders", tmp_path)["text"]
    assert "Timer set" in ask("timer 5 minutes", tmp_path)["text"]
    ask("note: buy milk", tmp_path)
    assert "buy milk" in ask("my notes", tmp_path)["text"]
    ask("todo: finish MewOS", tmp_path)
    assert "finish MewOS" in ask("my todos", tmp_path)["text"]


def test_17_system_facts(tmp_path):
    assert "Storage:" in ask("how much storage", tmp_path)["text"]


def test_18_chat_llm_disabled_honest(tmp_path):
    r = ask("tell me a story", tmp_path)
    assert r["kind"] == "chat" and "not" in r["text"]
    state = brain.llm_status(tmp_path / "none.json")
    assert state["enabled"] is False and state["model"] == "Qwen3-1.7B"
    assert brain.llm_answer("hi", tmp_path / "none.json") is None


def test_19_summarise_local(tmp_path):
    text = ("MewOS is our operating system with AutoMoto built in. "
            "AutoMoto controls every tool in MewOS locally. "
            "The weather was mentioned once in passing here today. "
            "MewOS updates each module alone from a signed registry.")
    out = ask("summarise: " + text, tmp_path)["text"]
    assert "Local summary" in out and "MewOS" in out


def test_20_draft_with_approval(tmp_path):
    r = ask("draft message to Yasin saying meeting at five", tmp_path)
    assert r["kind"] == "draft" and "not sent" in r["text"]


def test_21_translate_honest(tmp_path):
    assert "will not fake" in ask("translate hello to Bengali",
                                  tmp_path)["text"]


def test_22_voice_option_off(tmp_path):
    out = ask("is voice on", tmp_path)["text"]
    assert "option" in out and "never the main control" in out


def test_23_24_log_undo_approvals(tmp_path):
    r = ask("delete my photos", tmp_path)
    assert r["kind"] == "approval"
    assert "approval" in r["text"]
    assert brain.CAPABILITIES and len(brain.CAPABILITIES) == 24
