#!/usr/bin/env python3
"""Mew Brain — MewOS local basic brain, hybrid Level 1.

Deterministic own engine: exact things are answered exactly, offline,
instantly, with no model. Calculations, percentages, world clock,
dates, conversions, file/folder/image search, search inside text,
reminders, notes, system facts and extractive summaries all run
locally. Anything live (currency rates, weather, news) is labelled
internet-needed and handed to the default browser — never guessed.

Level 2 (optional, not downloaded): a small local LLM adviser
(Qwen3-1.7B, Apache 2.0) for chat/explain/draft only. It is disabled
until its module is downloaded, it never overrides a deterministic
answer, and its answers are labelled "may be wrong".

Voice is only an option inside AutoMoto, off by default.
Approvals: send/pay/delete/publish/system always wait for the user.
Every action is logged in plain English with undo where safe.
"""
import ast
import json
import math
import os
import re
import shutil
import time
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote_plus
from zoneinfo import ZoneInfo

try:
    import automoto_core as core
except ImportError:  # when imported as desktop.mew_brain in tests
    from desktop import automoto_core as core  # type: ignore

# ---------------------------------------------------------------- LLM adviser
LLM_MODULE = {
    "id": "local-llm",
    "name": "Local chat model (optional)",
    "model": "Qwen3-1.7B",
    "licence": "Apache 2.0",
    "download_gb": 1.4,
    "ram_gb": 2,
    "enabled": False,
    "downloaded": False,
    "role": "adviser only — chat, explain, draft; never overrides "
            "deterministic answers; answers labelled may be wrong",
}


def llm_status(config_path=None):
    """Optional LLM module state. Disabled until downloaded by user."""
    path = Path(config_path or Path.home() / ".config" / "mewos"
                / "local-llm.json")
    state = dict(LLM_MODULE)
    try:
        saved = json.loads(path.read_text())
        state.update({k: saved[k] for k in ("enabled", "downloaded")
                      if k in saved})
    except Exception:
        pass
    if not state["downloaded"]:
        state["enabled"] = False
    return state


def llm_answer(text, config_path=None):
    """Adviser-only chat. Honest placeholder until module downloaded."""
    state = llm_status(config_path)
    if not state["enabled"]:
        return None
    return ("(Local chat model, may be wrong) I am not able to answer "
            "that yet in this build.")


# ---------------------------------------------------------------- store
def store_path(store_dir=None):
    base = Path(store_dir or os.environ.get(
        "XDG_STATE_HOME", Path.home() / ".local" / "state") + "/mewos")
    return base / "brain.json"


def load_store(store_dir=None):
    try:
        data = json.loads(store_path(store_dir).read_text())
    except Exception:
        data = {}
    for key in ("reminders", "timers", "notes", "todos"):
        data.setdefault(key, [])
    return data


def save_store(data, store_dir=None):
    path = store_path(store_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))
    return path


# ---------------------------------------------------------------- maths
def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v = _eval(node.operand)
        return v if isinstance(node.op, ast.UAdd) else -v
    if isinstance(node, ast.BinOp):
        a, b = _eval(node.left), _eval(node.right)
        ops = {ast.Add: a + b, ast.Sub: a - b, ast.Mult: a * b,
               ast.Div: a / b if b else (_ for _ in ()).throw(
                   ZeroDivisionError("divide by zero")),
               ast.Pow: a ** b, ast.Mod: a % b}
        if type(node.op) in ops:
            return ops[type(node.op)]
    raise ValueError("not a plain calculation")


def calculate(expr):
    expr = (expr or "").replace("×", "*").replace("÷", "/") \
        .replace("^", "**").replace(",", "")
    expr = re.sub(r"\bplus\b", "+", expr, flags=re.I)
    expr = re.sub(r"\bminus\b", "-", expr, flags=re.I)
    expr = re.sub(r"\btimes\b", "*", expr, flags=re.I)
    expr = re.sub(r"\bdivided by\b", "/", expr, flags=re.I)
    if not re.fullmatch(r"[0-9+\-*/().% ]+", expr.strip()):
        raise ValueError("not a plain calculation")
    if "%" in expr:
        raise ValueError("percent handled separately")
    value = _eval(ast.parse(expr, mode="eval"))
    if not math.isfinite(value):
        raise ValueError("answer too large")
    return value


def fmt_num(v):
    if abs(v - round(v)) < 1e-9:
        return f"{int(round(v)):,}"
    return f"{v:,.6f}".rstrip("0").rstrip(".")


def percent_answer(q):
    m = re.search(r"(-?[\d,]+(?:\.\d+)?)\s*%\s*of\s*(-?[\d,]+(?:\.\d+)?)", q, re.I)
    if m:
        p, whole = float(m.group(1).replace(",", "")), \
            float(m.group(2).replace(",", ""))
        return f"{fmt_num(p)}% of {fmt_num(whole)} = {fmt_num(p / 100 * whole)}"
    m = re.search(r"(-?[\d,]+(?:\.\d+)?)\s+is what (?:percent|%) of\s+"
                  r"(-?[\d,]+(?:\.\d+)?)", q, re.I)
    if m and float(m.group(2).replace(",", "")):
        a, b = (float(m.group(i).replace(",", "")) for i in (1, 2))
        return f"{fmt_num(a)} is {fmt_num(a / b * 100)}% of {fmt_num(b)}"
    m = re.search(r"add\s+(-?[\d.]+)\s*%\s*(?:to|on)\s*(-?[\d,]+(?:\.\d+)?)", q, re.I)
    if m:
        p, whole = float(m.group(1)), float(m.group(2).replace(",", ""))
        return (f"{fmt_num(whole)} + {fmt_num(p)}% = "
                f"{fmt_num(whole * (1 + p / 100))}")
    m = re.search(r"(?:take|subtract)\s+(-?[\d.]+)\s*%\s*(?:off|from)\s*"
                  r"(-?[\d,]+(?:\.\d+)?)", q, re.I)
    if m:
        p, whole = float(m.group(1)), float(m.group(2).replace(",", ""))
        return (f"{fmt_num(whole)} − {fmt_num(p)}% = "
                f"{fmt_num(whole * (1 - p / 100))}")
    return None


# ---------------------------------------------------------------- world clock
PLACES = {
    "london": "Europe/London", "uk": "Europe/London",
    "united kingdom": "Europe/London", "england": "Europe/London",
    "birmingham": "Europe/London", "dhaka": "Asia/Dhaka",
    "bangladesh": "Asia/Dhaka", "india": "Asia/Kolkata",
    "delhi": "Asia/Kolkata", "mumbai": "Asia/Kolkata",
    "pakistan": "Asia/Karachi", "karachi": "Asia/Karachi",
    "lahore": "Asia/Karachi", "islamabad": "Asia/Karachi",
    "dubai": "Asia/Dubai", "uae": "Asia/Dubai",
    "saudi arabia": "Asia/Riyadh", "riyadh": "Asia/Riyadh",
    "makkah": "Asia/Riyadh", "mecca": "Asia/Riyadh",
    "madinah": "Asia/Riyadh", "medina": "Asia/Riyadh",
    "qatar": "Asia/Qatar", "doha": "Asia/Qatar",
    "turkey": "Europe/Istanbul", "istanbul": "Europe/Istanbul",
    "egypt": "Africa/Cairo", "cairo": "Africa/Cairo",
    "nigeria": "Africa/Lagos", "lagos": "Africa/Lagos",
    "south africa": "Africa/Johannesburg",
    "johannesburg": "Africa/Johannesburg",
    "france": "Europe/Paris", "paris": "Europe/Paris",
    "germany": "Europe/Berlin", "berlin": "Europe/Berlin",
    "spain": "Europe/Madrid", "madrid": "Europe/Madrid",
    "italy": "Europe/Rome", "rome": "Europe/Rome",
    "ireland": "Europe/Dublin", "dublin": "Europe/Dublin",
    "new york": "America/New_York", "usa": "America/New_York",
    "america": "America/New_York", "washington": "America/New_York",
    "toronto": "America/Toronto", "canada": "America/Toronto",
    "chicago": "America/Chicago", "los angeles": "America/Los_Angeles",
    "california": "America/Los_Angeles",
    "sydney": "Australia/Sydney", "australia": "Australia/Sydney",
    "tokyo": "Asia/Tokyo", "japan": "Asia/Tokyo",
    "beijing": "Asia/Shanghai", "china": "Asia/Shanghai",
    "shanghai": "Asia/Shanghai", "singapore": "Asia/Singapore",
    "malaysia": "Asia/Kuala_Lumpur", "kuala lumpur": "Asia/Kuala_Lumpur",
    "indonesia": "Asia/Jakarta", "jakarta": "Asia/Jakarta",
    "nepal": "Asia/Kathmandu", "kathmandu": "Asia/Kathmandu",
    "sri lanka": "Asia/Colombo", "colombo": "Asia/Colombo",
    "afghanistan": "Asia/Kabul", "kabul": "Asia/Kabul",
    "iran": "Asia/Tehran", "tehran": "Asia/Tehran",
    "iraq": "Asia/Baghdad", "baghdad": "Asia/Baghdad",
    "new zealand": "Pacific/Auckland", "auckland": "Pacific/Auckland",
}


def world_clock(place, now=None):
    key = re.sub(r"^(the|in)\s+", "", (place or "").strip().lower()
                 .rstrip("?.!"))
    tz_name = PLACES.get(key)
    if not tz_name:
        return None
    now = now or datetime.now(ZoneInfo(tz_name))
    local = now.astimezone(ZoneInfo(tz_name)) \
        if now.tzinfo else now.replace(tzinfo=ZoneInfo(tz_name))
    return (f"Time in {key.title()} ({tz_name}): "
            f"{local.strftime('%H:%M')} on "
            f"{local.strftime('%A %d %B %Y')}")


# ---------------------------------------------------------------- dates
def parse_date(text):
    text = text.strip().rstrip("?.!")
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %B %Y",
                "%d %b %Y", "%B %d %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    return None


def date_answer(q, today=None):
    today = today or date.today()
    low = q.lower()
    if re.search(r"\b(today|what day|what date)\b", low) and \
            not re.search(r"born|between|until|since", low):
        return f"Today is {today.strftime('%A %d %B %Y')}."
    m = re.search(r"(?:born on|date of birth|dob)\s+(.+)", low)
    if m and (d := parse_date(m.group(1))):
        years = today.year - d.year - \
            ((today.month, today.day) < (d.month, d.day))
        return f"Born {d.strftime('%d %B %Y')} — age {years} years."
    m = re.search(r"days between\s+(.+?)\s+and\s+(.+)", low)
    if m and (a := parse_date(m.group(1))) and (b := parse_date(m.group(2))):
        return f"{abs((b - a).days):,} days between " \
               f"{a.strftime('%d %B %Y')} and {b.strftime('%d %B %Y')}."
    m = re.search(r"days (?:until|to)\s+(.+)", low)
    if m and (d := parse_date(m.group(1))):
        n = (d - today).days
        return (f"{n:,} days until {d.strftime('%d %B %Y')}."
                if n >= 0 else
                f"{d.strftime('%d %B %Y')} was {-n:,} days ago.")
    m = re.search(r"what day (?:is|was)\s+(.+)", low)
    if m and (d := parse_date(m.group(1))):
        return f"{d.strftime('%d %B %Y')} is a {d.strftime('%A')}."
    return None


# ---------------------------------------------------------------- conversions
UNITS = {  # to base: metre, kilogram, litre, byte
    "km": ("length", 1000), "kilometre": ("length", 1000),
    "kilometer": ("length", 1000), "m": ("length", 1),
    "metre": ("length", 1), "meter": ("length", 1),
    "cm": ("length", 0.01), "mm": ("length", 0.001),
    "mile": ("length", 1609.344), "miles": ("length", 1609.344),
    "yard": ("length", 0.9144), "feet": ("length", 0.3048),
    "foot": ("length", 0.3048), "inch": ("length", 0.0254),
    "inches": ("length", 0.0254),
    "kg": ("mass", 1), "kilogram": ("mass", 1), "g": ("mass", 0.001),
    "gram": ("mass", 0.001), "lb": ("mass", 0.45359237),
    "lbs": ("mass", 0.45359237), "pound": ("mass", 0.45359237),
    "pounds": ("mass", 0.45359237), "ounce": ("mass", 0.0283495),
    "oz": ("mass", 0.0283495), "tonne": ("mass", 1000),
    "litre": ("volume", 1), "liter": ("volume", 1), "l": ("volume", 1),
    "ml": ("volume", 0.001), "gallon": ("volume", 4.54609),
    "gb": ("data", 1e9), "mb": ("data", 1e6), "kb": ("data", 1e3),
    "tb": ("data", 1e12), "byte": ("data", 1), "bytes": ("data", 1),
}


def conversion_answer(q):
    m = re.search(r"(-?[\d,]+(?:\.\d+)?)\s*°?\s*([cf])\b.*\b(?:to|in)\s*°?\s*([cf])\b",
                  q, re.I)
    if m:
        v, a, b = float(m.group(1).replace(",", "")), \
            m.group(2).lower(), m.group(3).lower()
        out = v if a == b else (v * 9 / 5 + 32 if a == "c"
                                else (v - 32) * 5 / 9)
        return f"{fmt_num(v)}°{a.upper()} = {fmt_num(out)}°{b.upper()}"
    m = re.search(r"(-?[\d,]+(?:\.\d+)?)\s*([a-z]+)\s+(?:to|in)\s+([a-z]+)\b",
                  q, re.I)
    if m:
        v = float(m.group(1).replace(",", ""))
        a, b = m.group(2).lower(), m.group(3).lower()
        a = a[:-1] if a.endswith("s") and a not in UNITS else a
        b = b[:-1] if b.endswith("s") and b not in UNITS else b
        if a in UNITS and b in UNITS and UNITS[a][0] == UNITS[b][0]:
            out = v * UNITS[a][1] / UNITS[b][1]
            return f"{fmt_num(v)} {a} = {fmt_num(out)} {b}"
    return None


# ---------------------------------------------------------------- search
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg",
             ".heic", ".tif", ".tiff"}
TEXT_EXT = {".txt", ".md", ".py", ".json", ".csv", ".log", ".html",
            ".xml", ".ini", ".cfg", ".sh", ".js", ".css"}
SKIP = {".cache", ".local", ".config", "snap", ".mozilla", "__pycache__"}


def _walk(roots):
    for root in roots or [Path.home()]:
        root = Path(root)
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames
                           if d not in SKIP and not d.startswith(".")]
            yield Path(dirpath), dirnames, filenames


def search_files(query, roots=None, kind="file", limit=50):
    needle = (query or "").lower().strip()
    hits = []
    for dirpath, dirnames, filenames in _walk(roots):
        if kind == "folder":
            for name in dirnames:
                if needle in name.lower():
                    hits.append(str(dirpath / name))
        else:
            for name in filenames:
                ext = Path(name).suffix.lower()
                if kind == "image" and ext not in IMAGE_EXT:
                    continue
                if needle in name.lower() or not needle:
                    hits.append(str(dirpath / name))
        if len(hits) >= limit:
            return hits[:limit]
    return hits


def search_inside(query, roots=None, limit=20):
    needle = (query or "").lower().strip()
    hits = []
    for dirpath, _dirs, filenames in _walk(roots):
        for name in filenames:
            path = dirpath / name
            if path.suffix.lower() not in TEXT_EXT:
                continue
            try:
                if path.stat().st_size > 2_000_000:
                    continue
                for i, line in enumerate(
                        path.read_text(encoding="utf-8",
                                       errors="replace").splitlines(), 1):
                    if needle in line.lower():
                        hits.append(f"{path}:{i}: {line.strip()[:160]}")
                        break
            except OSError:
                continue
            if len(hits) >= limit:
                return hits
    return hits


# ---------------------------------------------------------------- summaries
def summarise(text, sentences=3):
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text or "")
             if len(s.strip()) > 20]
    if not parts:
        return "Nothing long enough to summarise locally."
    words = Counter(re.findall(r"[a-z]{4,}", (text or "").lower()))
    scored = sorted(parts, key=lambda s: sum(
        words[w] for w in re.findall(r"[a-z]{4,}", s.lower())),
        reverse=True)
    chosen = [s for s in parts if s in scored[:sentences]]
    return "Local summary (extractive, your own words kept): " + \
        " ".join(chosen)


def system_facts():
    total, used, free = shutil.disk_usage(Path.home())
    gb = 1024 ** 3
    ram = ""
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                ram = f"RAM {int(line.split()[1]) / 1024 / 1024:.1f} GB. "
    except Exception:
        pass
    battery = ""
    for cap in Path("/sys/class/power_supply").glob("BAT*/capacity"):
        try:
            battery = f"Battery {cap.read_text().strip()}%. "
        except Exception:
            pass
    return (f"Storage: {used / gb:.1f} GB used, {free / gb:.1f} GB free "
            f"of {total / gb:.1f} GB. {ram}{battery}"
            f"Computer: {os.uname().nodename}.")


# ---------------------------------------------------------------- main answer
def _result(kind, text, action=None, undo="nothing changed, no undo needed"):
    return {"kind": kind, "text": text, "action": action, "undo": undo}


def answer(text, roots=None, store_dir=None, now=None, today=None,
           config_path=None, log=True):
    """Answer one typed task deterministically. Returns dict with
    kind, text, optional action (open-url / open-tool), undo text."""
    q = (text or "").strip()
    low = q.lower()
    if not q:
        return _result("empty", "Type a task, a calculation, or a question.")

    def done(result):
        if log:
            core.log_activity("Local brain: " + result["kind"], q,
                              result["undo"])
        return result

    # 19 explain / summarise locally (extractive)
    m = re.match(r"(?:summarise|summarize|explain)[:\s]+(.+)", q, re.I | re.S)
    if m and len(m.group(1)) > 80:
        return done(_result("summary", summarise(m.group(1))))

    # 24 approvals first — never bypassed by any capability below
    reason = core.needs_approval(q)
    draft = re.match(r"draft (?:a )?(?:message|email|text)?\s*(?:to\s+(\S+))?"
                     r"\s*(?:saying|:)?\s*(.*)", low)
    if draft and not re.search(r"\bsend\b", low):
        who = draft.group(1) or "them"
        body = draft.group(2).strip() or "(your words here)"
        return done(_result(
            "draft",
            f"Draft to {who} (not sent — you approve before sending):\n"
            f"\"{body}\"",
            undo="draft only, nothing sent"))
    if reason:
        return done(_result(
            "approval",
            f"This involves {reason}. AutoMoto never does this without "
            f"your approval: {q}",
            action={"type": "approval", "reason": reason, "task": q},
            undo="nothing done yet"))

    # 2 percentages, then 1 calculations
    if (text_out := percent_answer(q)):
        return done(_result("percent", text_out))
    calc_q = re.sub(r"^(what is|calculate|calc|how much is)\s+", "", low)
    if re.fullmatch(r"[0-9+\-*/().×÷^ ]+", calc_q) and \
            re.search(r"[+\-*/×÷^]", calc_q):
        try:
            return done(_result(
                "calculation",
                f"{calc_q.strip()} = {fmt_num(calculate(calc_q))}"))
        except Exception as e:
            return done(_result("calculation",
                                f"I cannot calculate that safely: {e}"))

    # 3 world clock
    m = re.search(r"(?:time|clock)(?: is it)? (?:in|at) (.+)", low) or \
        re.search(r"what time in (.+)", low)
    if m:
        out = world_clock(m.group(1), now=now)
        if out:
            return done(_result("world-clock", out))
        return done(_result(
            "world-clock",
            "I do not know that place yet. Try a country or big city, "
            "for example Dhaka, London or New York."))

    # 4 dates
    if (out := date_answer(q, today=today)):
        return done(_result("date", out))

    # 6 currency — live rate needs internet, never faked offline
    if re.search(r"\b(gbp|usd|eur|bdt|pkr|inr|aed|pound|dollar|euro|"
                 r"taka|rupee|dirham)s?\b.*\b(to|in)\b.*\b(gbp|usd|eur|"
                 r"bdt|pkr|inr|aed|pound|dollar|euro|taka|rupee|"
                 r"dirham)s?\b", low) or "exchange rate" in low:
        url = core.web_search_url(q)
        return done(_result(
            "currency",
            "Currency rates change and need the internet — I will not "
            f"guess a rate offline. Opening a live search: {url}",
            action={"type": "open-url", "url": url},
            undo="close the browser tab to undo"))

    # 5 conversions
    if (out := conversion_answer(q)):
        return done(_result("conversion", out))

    # 13 weather / 14 news — internet, browser handoff, never guessed
    if re.search(r"\b(weather|forecast|rain|temperature outside)\b", low):
        url = core.web_search_url(q)
        return done(_result(
            "weather",
            "Weather is live and needs the internet. Opening it in "
            f"your default browser: {url}",
            action={"type": "open-url", "url": url},
            undo="close the browser tab to undo"))
    if re.search(r"\b(news|score|match result|latest|headlines)\b", low):
        url = core.web_search_url(q)
        return done(_result(
            "news",
            "Live facts need the internet — I never guess them offline. "
            f"Opening a search in your default browser: {url}",
            action={"type": "open-url", "url": url},
            undo="close the browser tab to undo"))

    # 15 reminders / timers, 16 notes / to-do (stored locally)
    store = load_store(store_dir)
    m = re.match(r"(?:remind me(?: to)?|reminder:?)\s+(.+)", q, re.I)
    if m:
        store["reminders"].append(
            {"text": m.group(1), "created": time.strftime("%Y-%m-%d %H:%M")})
        save_store(store, store_dir)
        return done(_result(
            "reminder", f"Reminder saved locally: {m.group(1)}",
            undo="say 'delete reminder' with approval, or edit notes"))
    m = re.match(r"(?:set (?:a )?timer|timer)\s+(?:for\s+)?(\d+)\s*"
                 r"(second|minute|hour)s?", low)
    if m:
        secs = int(m.group(1)) * {"second": 1, "minute": 60,
                                   "hour": 3600}[m.group(2)]
        store["timers"].append({"seconds": secs,
                                "created": time.strftime("%Y-%m-%d %H:%M")})
        save_store(store, store_dir)
        return done(_result(
            "timer", f"Timer set locally for {m.group(1)} {m.group(2)}s "
            f"({secs:,} seconds).",
            undo="timer entry stored locally only"))
    if low in ("my reminders", "show reminders", "list reminders"):
        items = [r["text"] for r in store["reminders"]]
        return done(_result("reminder", "Reminders:\n" +
                            ("\n".join(items) if items else "None saved.")))
    m = re.match(r"(?:note|remember)[:\s]+(.+)", q, re.I)
    if m:
        store["notes"].append({"text": m.group(1),
                                "created": time.strftime("%Y-%m-%d %H:%M")})
        save_store(store, store_dir)
        return done(_result("note", f"Note saved locally: {m.group(1)}",
                            undo="note stored locally only"))
    m = re.match(r"(?:todo|to-do|add to (?:my )?list)[:\s]+(.+)", q, re.I)
    if m:
        store["todos"].append({"text": m.group(1), "done": False})
        save_store(store, store_dir)
        return done(_result("todo", f"Added to your to-do list: {m.group(1)}",
                            undo="to-do stored locally only"))
    if low in ("my notes", "show notes", "list notes"):
        items = [n["text"] for n in store["notes"]]
        return done(_result("note", "Notes:\n" +
                            ("\n".join(items) if items else "None saved.")))
    if low in ("my todos", "my to-do list", "show todos", "list todos"):
        items = [("✓ " if t["done"] else "• ") + t["text"]
                 for t in store["todos"]]
        return done(_result("todo", "To-do list:\n" +
                            ("\n".join(items) if items else "Empty.")))

    # 17 system facts
    if re.search(r"\b(storage|disk space|battery|ram|memory|system info|"
                 r"computer name)\b", low):
        return done(_result("system", system_facts()))

    # 21 translate — honest placeholder until LLM module
    if re.match(r"translate\b", low):
        return done(_result(
            "translate",
            "Offline translation arrives with the optional local chat "
            "model module (not downloaded). I will not fake a "
            "translation. Web search can translate now — say "
            "'search the web for translate …'."))

    # 22 voice option status
    if re.search(r"\bvoice\b", low):
        on = core.voice_enabled()
        return done(_result(
            "voice",
            f"Voice is an option inside AutoMoto and is currently "
            f"{'on' if on else 'off'}. Typing always works; voice is "
            "never the main control. Tick the voice box to change it."))

    # 23 activity log / undo
    if re.search(r"\b(activity log|what did you do|history)\b", low):
        lines = core.read_activity(10)
        return done(_result("log", "\n".join(lines) if lines
                            else "Nothing in the activity log yet."))
    if low.strip() in ("undo", "undo that"):
        lines = core.read_activity(5)
        return done(_result(
            "undo",
            "Last actions:\n" + ("\n".join(lines) if lines else "None.") +
            "\nUndo text is shown with each entry; nothing was changed "
            "by asking."))

    # 10 search inside text files
    m = re.match(r"(?:search inside|find text|grep)\s+(.+)", low)
    if m:
        hits = search_inside(m.group(1).strip(" '\""), roots)
        return done(_result(
            "search-inside",
            "\n".join(hits) if hits else
            f"No text file contains '{m.group(1)}'."))

    # 7/8/9 file, folder, image search
    m = re.match(r"(?:find|search for|locate|show)\s+(?:the\s+)?"
                 r"(images?|photos?|pictures?|folders?|files?)?\s*(.*)", low)
    if m and (m.group(1) or "." in m.group(2)):
        kind_word = (m.group(1) or "file").rstrip("s")
        kind = {"image": "image", "photo": "image", "picture": "image",
                "folder": "folder"}.get(kind_word, "file")
        query = re.sub(r"^(called|named)\s+", "", m.group(2).strip())
        hits = search_files(query, roots, kind=kind)
        label = {"image": "Images", "folder": "Folders"}.get(kind, "Files")
        return done(_result(
            f"{kind}-search",
            f"{label} matching '{query}':\n" + "\n".join(hits)
            if hits else f"No {kind} matching '{query}' was found."))

    # 11 open app / tool, build/create routing (existing core rules)
    kind, detail = core.classify_command(q)
    if kind == "open-tool":
        name = [t[1] for t in core.TOOLS if t[0] == detail][0]
        return done(_result("open-tool", f"Opening {name}…",
                            action={"type": "open-tool", "tool": detail},
                            undo="close its window to undo"))
    if kind == "file-search":
        hits = search_files(detail, roots)
        return done(_result(
            "file-search",
            "\n".join(hits) if hits else
            f"No file with '{detail}' in its name was found."))

    # 12 web search in default browser
    if kind == "web-search" or low.startswith(("search ", "look up ")):
        query = detail if kind == "web-search" else \
            re.sub(r"^(search|look up)\s+(for\s+)?", "", low)
        url = core.web_search_url(query)
        return done(_result(
            "web-search",
            f"Opening a web search in your default browser: {url}",
            action={"type": "open-url", "url": url},
            undo="close the browser tab to undo"))

    # 18 chat — LLM adviser only, disabled until downloaded
    llm = llm_answer(q, config_path)
    if llm:
        return done(_result("chat-llm", llm))
    state = llm_status(config_path)
    return done(_result(
        "chat",
        "I can do exact things locally now: calculations, percentages, "
        "world clock, dates, conversions, file/folder/image search, "
        "search inside text, reminders, notes, system facts, summaries "
        "and web search in your default browser. Free chat arrives "
        f"with the optional {state['model']} module "
        f"(~{state['download_gb']} GB, {state['licence']}, not "
        "downloaded yet) — I will not fake an answer."))


CAPABILITIES = [
    "Calculations", "Percentages", "World clock", "Date facts and age",
    "Unit conversions", "Currency (internet, labelled)",
    "File search", "Folder search", "Image search",
    "Search inside text files", "Open any app",
    "Web search in default browser", "Weather (internet, labelled)",
    "News and live facts (internet, never guessed)",
    "Reminders and timers", "Notes and to-do", "System facts",
    "Basic offline chat (optional LLM module, may be wrong)",
    "Explain and summarise locally",
    "Draft messages with approval", "Translate (LLM module)",
    "Voice option only, off by default", "Activity log and undo",
    "Approvals before send/pay/delete/publish",
]
