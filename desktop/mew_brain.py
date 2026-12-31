#!/usr/bin/env python3
"""Mew Brain — MewOS local basic brain, hybrid Level 1+.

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
import hashlib
import struct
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
    for key in ("reminders", "timers", "notes", "todos", "history"):
        data.setdefault(key, [])
    data.setdefault("context", {})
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
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        if isinstance(node.op, ast.Mult):
            return a * b
        if isinstance(node.op, ast.Div):
            if not b:
                raise ZeroDivisionError("divide by zero")
            return a / b
        if isinstance(node.op, ast.Pow):
            if abs(b) > 1000:
                raise ValueError("power too large")
            return a ** b
        if isinstance(node.op, ast.Mod):
            return a % b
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
    "scotland": "Europe/London", "wales": "Europe/London",
    "manchester": "Europe/London", "leeds": "Europe/London",
    "kolkata": "Asia/Kolkata", "chennai": "Asia/Kolkata",
    "hyderabad": "Asia/Kolkata", "bangalore": "Asia/Kolkata",
    "abu dhabi": "Asia/Dubai", "muscat": "Asia/Muscat",
    "oman": "Asia/Muscat", "kuwait": "Asia/Kuwait",
    "bahrain": "Asia/Bahrain", "accra": "Africa/Accra",
    "ghana": "Africa/Accra", "nairobi": "Africa/Nairobi",
    "kenya": "Africa/Nairobi", "cape town": "Africa/Johannesburg",
    "moscow": "Europe/Moscow", "kyiv": "Europe/Kyiv",
    "athens": "Europe/Athens", "greece": "Europe/Athens",
    "lisbon": "Europe/Lisbon", "portugal": "Europe/Lisbon",
    "amsterdam": "Europe/Amsterdam", "netherlands": "Europe/Amsterdam",
    "brussels": "Europe/Brussels", "zurich": "Europe/Zurich",
    "vienna": "Europe/Vienna", "stockholm": "Europe/Stockholm",
    "oslo": "Europe/Oslo", "copenhagen": "Europe/Copenhagen",
    "helsinki": "Europe/Helsinki", "warsaw": "Europe/Warsaw",
    "prague": "Europe/Prague", "budapest": "Europe/Budapest",
    "seoul": "Asia/Seoul", "south korea": "Asia/Seoul",
    "hong kong": "Asia/Hong_Kong", "taipei": "Asia/Taipei",
    "bangkok": "Asia/Bangkok", "thailand": "Asia/Bangkok",
    "hanoi": "Asia/Ho_Chi_Minh", "vietnam": "Asia/Ho_Chi_Minh",
    "manila": "Asia/Manila", "perth": "Australia/Perth",
    "melbourne": "Australia/Melbourne", "brisbane": "Australia/Brisbane",
    "adelaide": "Australia/Adelaide", "honolulu": "Pacific/Honolulu",
    "hawaii": "Pacific/Honolulu", "anchorage": "America/Anchorage",
    "denver": "America/Denver", "phoenix": "America/Phoenix",
    "dallas": "America/Chicago", "houston": "America/Chicago",
    "miami": "America/New_York", "atlanta": "America/New_York",
    "boston": "America/New_York", "vancouver": "America/Vancouver",
    "montreal": "America/Toronto", "mexico city": "America/Mexico_City",
    "sao paulo": "America/Sao_Paulo", "brazil": "America/Sao_Paulo",
    "buenos aires": "America/Argentina/Buenos_Aires",
    "santiago": "America/Santiago", "lima": "America/Lima",
    "bogota": "America/Bogota",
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
    "stone": ("mass", 6.35029), "stones": ("mass", 6.35029),
    "pint": ("volume", 0.568261), "pints": ("volume", 0.568261),
    "cup": ("volume", 0.236588), "cups": ("volume", 0.236588),
    "acre": ("area", 4046.86), "acres": ("area", 4046.86),
    "hectare": ("area", 10000), "hectares": ("area", 10000),
    "second": ("time", 1), "seconds": ("time", 1),
    "minute": ("time", 60), "minutes": ("time", 60),
    "hour": ("time", 3600), "hours": ("time", 3600),
    "day": ("time", 86400), "days": ("time", 86400),
    "week": ("time", 604800), "weeks": ("time", 604800),
    "mph": ("speed", 0.44704), "kmh": ("speed", 0.277778),
    "kph": ("speed", 0.277778),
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



# ---------------------------------------------------------------- Level 1+
WORD_NUMBERS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
    "ninety": 90,
}


def words_to_numbers(text):
    """'twenty five plus three hundred' -> '25 + 300' (exact, local)."""
    text = (text or "").lower().replace("-", " ")
    # compound tens: twenty five -> 25
    def compound(m):
        return str(WORD_NUMBERS[m.group(1)] + WORD_NUMBERS[m.group(2)])
    text = re.sub(r"\b(twenty|thirty|forty|fifty|sixty|seventy|eighty|"
                  r"ninety) (one|two|three|four|five|six|seven|eight|"
                  r"nine)\b", compound, text)
    for scale, mult in (("billion", 1_000_000_000), ("million", 1_000_000),
                        ("thousand", 1_000), ("hundred", 100)):
        def scaled(m, mult=mult):
            base = WORD_NUMBERS.get(m.group(1), 1) if m.group(1) else 1
            return str(base * mult)
        text = re.sub(r"\b(?:(\w+) )?" + scale + r"\b",
                      lambda m: scaled(m) if (not m.group(1) or
                      m.group(1) in WORD_NUMBERS) else m.group(0), text)
    for word, value in WORD_NUMBERS.items():
        text = re.sub(rf"\b{word}\b", str(value), text)
    return text


def normalise_phrasing(q):
    """Strip natural lead-ins: please / tell me / what's / how much is…"""
    text = (q or "").strip()
    for _ in range(3):
        text = _strip_lead_in(text)
    return text.strip()


def _strip_lead_in(text):
    text = re.sub(r"^(hey|hi|hello)\s+automoto[,!]?\s*", "", text, flags=re.I)
    text = re.sub(r"^(please\s+)?(can|could|would)\s+you\s+", "", text,
                  flags=re.I)
    text = re.sub(r"^(please\s+)?(tell me|show me|give me|find out)\s+",
                  "", text, flags=re.I)
    text = re.sub(r"^what(?:'s| is)\s+", "", text, flags=re.I)
    text = re.sub(r"^how much is\s+", "", text, flags=re.I)
    text = re.sub(r"^how many\s+", "how many ", text, flags=re.I)
    return text.strip()


def money_maths(q):
    """Tip, discount, VAT, split bill, fractions, powers/roots."""
    low = words_to_numbers(q.lower().replace("£", " ").replace("$", " "))
    m = re.search(r"(-?[\d.]+)\s*%\s*tip on\s*(-?[\d,]+(?:\.\d+)?)", low)
    if m:
        p, bill = float(m.group(1)), float(m.group(2).replace(",", ""))
        tip = bill * p / 100
        return (f"{fmt_num(p)}% tip on {fmt_num(bill)} = {fmt_num(tip)} "
                f"tip, {fmt_num(bill + tip)} total")
    m = re.search(r"(-?[\d.]+)\s*%\s*discount (?:off|on)\s*"
                  r"(-?[\d,]+(?:\.\d+)?)", low)
    if m:
        p, price = float(m.group(1)), float(m.group(2).replace(",", ""))
        return (f"{fmt_num(price)} with {fmt_num(p)}% discount = "
                f"{fmt_num(price * (1 - p / 100))} "
                f"(you save {fmt_num(price * p / 100)})")
    m = re.search(r"(-?[\d,]+(?:\.\d+)?)\s*(?:with|plus|including)\s*"
                  r"(-?[\d.]+)\s*%\s*vat", low)
    if m:
        price, p = float(m.group(1).replace(",", "")), float(m.group(2))
        return (f"{fmt_num(price)} + {fmt_num(p)}% VAT = "
                f"{fmt_num(price * (1 + p / 100))}")
    m = re.search(r"(-?[\d,]+(?:\.\d+)?)\s*(?:without|excluding|before)\s*"
                  r"(-?[\d.]+)\s*%\s*vat", low)
    if m:
        price, p = float(m.group(1).replace(",", "")), float(m.group(2))
        return (f"{fmt_num(price)} before {fmt_num(p)}% VAT = "
                f"{fmt_num(price / (1 + p / 100))}")
    m = re.search(r"split\s*(-?[\d,]+(?:\.\d+)?)\s*(?:between|among|by)\s*"
                  r"(\d+)", low)
    if m and int(m.group(2)):
        total, people = float(m.group(1).replace(",", "")), int(m.group(2))
        return (f"{fmt_num(total)} split between {people} = "
                f"{fmt_num(total / people)} each")
    frac = {"half": 0.5, "quarter": 0.25, "third": 1 / 3,
            "three quarters": 0.75}
    m = re.search(r"(half|quarter|third|three quarters)\s+of\s+"
                  r"(-?[\d,]+(?:\.\d+)?)", low)
    if m:
        whole = float(m.group(2).replace(",", ""))
        return f"{m.group(1)} of {fmt_num(whole)} = {fmt_num(frac[m.group(1)] * whole)}"
    m = re.search(r"(\d+)\s*/\s*(\d+)\s+of\s+(-?[\d,]+(?:\.\d+)?)", low)
    if m and int(m.group(2)):
        whole = float(m.group(3).replace(",", ""))
        return (f"{m.group(1)}/{m.group(2)} of {fmt_num(whole)} = "
                f"{fmt_num(int(m.group(1)) / int(m.group(2)) * whole)}")
    m = re.search(r"square root of\s*(-?[\d,]+(?:\.\d+)?)", low)
    if m:
        v = float(m.group(1).replace(",", ""))
        if v < 0:
            return "Square root of a negative number is not a real number."
        return f"Square root of {fmt_num(v)} = {fmt_num(math.sqrt(v))}"
    m = re.search(r"(?:square of\s+)?(-?[\d,]+(?:\.\d+)?)\s+squared", low) or \
        re.search(r"square of\s+(-?[\d,]+(?:\.\d+)?)", low)
    if m:
        v = float(m.group(1).replace(",", ""))
        return f"{fmt_num(v)} squared = {fmt_num(v * v)}"
    m = re.search(r"(?:cube of\s+)?(-?[\d,]+(?:\.\d+)?)\s+cubed", low) or \
        re.search(r"cube of\s+(-?[\d,]+(?:\.\d+)?)", low)
    if m:
        v = float(m.group(1).replace(",", ""))
        return f"{fmt_num(v)} cubed = {fmt_num(v ** 3)}"
    m = re.search(r"(-?[\d,]+(?:\.\d+)?)\s+to the power(?: of)?\s+"
                  r"(-?[\d.]+)", low)
    if m:
        a, b = float(m.group(1).replace(",", "")), float(m.group(2))
        return f"{fmt_num(a)} to the power {fmt_num(b)} = {fmt_num(a ** b)}"
    return None


def time_difference(a_place, b_place, now=None):
    a = PLACES.get(a_place.strip().lower().rstrip("?.!"))
    b = PLACES.get(b_place.strip().lower().rstrip("?.!"))
    if not a or not b:
        return None
    base = now or datetime.now(ZoneInfo("UTC"))
    if base.tzinfo is None:
        base = base.replace(tzinfo=ZoneInfo("UTC"))
    ta = base.astimezone(ZoneInfo(a))
    tb = base.astimezone(ZoneInfo(b))
    diff = (tb.utcoffset() - ta.utcoffset()).total_seconds() / 3600
    ahead = "ahead of" if diff > 0 else "behind" if diff < 0 else "the same time as"
    hours = fmt_num(abs(diff))
    return (f"{b_place.strip().title()} is {hours} hours {ahead} "
            f"{a_place.strip().title()} "
            f"({ta.strftime('%H:%M')} in {a_place.strip().title()}, "
            f"{tb.strftime('%H:%M')} in "
            f"{b_place.strip().title()}).")


def date_arithmetic(q, today=None):
    today = today or date.today()
    low = words_to_numbers(q.lower())
    m = None if low.startswith("how many") else re.search(
        r"(?:date\s+)?in\s+(\d+)\s+(day|week|month|year)s?", low)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        days = n * {"day": 1, "week": 7, "month": 30, "year": 365}[unit]
        d = today + timedelta(days=days)
        return f"In {n} {unit}s it will be {d.strftime('%A %d %B %Y')}."
    m = re.search(r"(\d+)\s+(day|week|month|year)s?\s+ago", low)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        days = n * {"day": 1, "week": 7, "month": 30, "year": 365}[unit]
        d = today - timedelta(days=days)
        return f"{n} {unit}s ago was {d.strftime('%A %d %B %Y')}."
    m = re.search(r"add\s+(\d+)\s+days?\s+to\s+(.+)", low)
    if m and (d := parse_date(m.group(2))):
        out = d + timedelta(days=int(m.group(1)))
        return (f"{d.strftime('%d %B %Y')} + {m.group(1)} days = "
                f"{out.strftime('%A %d %B %Y')}.")
    m = re.search(r"how many (hours|minutes|seconds) in\s+"
                  r"(-?[\d.]+)\s+(day|week|hour|minute)s?", low)
    if m:
        per = {"day": 86400, "week": 604800, "hour": 3600, "minute": 60}
        total = float(m.group(2)) * per[m.group(3)]
        out = total / {"hours": 3600, "minutes": 60, "seconds": 1}[m.group(1)]
        return f"{fmt_num(float(m.group(2)))} {m.group(3)}s = {fmt_num(out)} {m.group(1)}."
    return None


VIDEO_EXT = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".wmv"}
DOC_EXT = {".pdf", ".doc", ".docx", ".odt", ".txt", ".md"}


def image_size(path):
    """Width/height from PNG/GIF/JPEG header, stdlib only."""
    try:
        data = Path(path).read_bytes()[:65536]
    except OSError:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        return struct.unpack("<HH", data[6:10])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return (w, h)
            length = struct.unpack(">H", data[i + 2:i + 4])[0]
            i += 2 + length
    return None


def filtered_search(q, roots=None, limit=50, today=None):
    """find pdf/images/videos, today/large/recent, image dimensions."""
    low = q.lower()
    if not re.search(r"\b(find|show|search|list)\b", low):
        return None
    exts = None
    label = "Files"
    if "pdf" in low:
        exts, label = {".pdf"}, "PDF files"
    elif re.search(r"\b(video|movie)s?\b", low):
        exts, label = VIDEO_EXT, "Videos"
    elif re.search(r"\b(image|photo|picture)s?\b", low):
        exts, label = IMAGE_EXT, "Images"
    elif re.search(r"\b(document|doc)s?\b", low):
        exts, label = DOC_EXT, "Documents"
    today_only = "today" in low
    large_only = bool(re.search(r"\b(large|big|huge)\b", low))
    recent = "recent" in low
    if not (exts or today_only or large_only or recent):
        return None
    today = today or date.today()
    min_w = None
    m = re.search(r"(?:wider than|at least)\s+(\d+)\s*(?:px|pixels)?", low)
    if m:
        min_w = int(m.group(1))
    hits = []
    for dirpath, _dirs, filenames in _walk(roots):
        for name in filenames:
            path = dirpath / name
            if exts and path.suffix.lower() not in exts:
                continue
            try:
                st = path.stat()
            except OSError:
                continue
            if today_only and date.fromtimestamp(st.st_mtime) != today:
                continue
            if large_only and st.st_size < 10_000_000:
                continue
            extra = f" ({st.st_size / 1e6:.1f} MB)"
            if label == "Images":
                size = image_size(path)
                if min_w and (not size or size[0] < min_w):
                    continue
                if size:
                    extra += f" {size[0]}×{size[1]}"
            hits.append((st.st_mtime, f"{path}{extra}"))
    hits.sort(reverse=True)
    lines = [h for _t, h in hits[:limit]]
    filt = " ".join(x for x in ("today" if today_only else "",
                                "large" if large_only else "",
                                "recent" if recent else "") if x)
    head = f"{label} {filt}".strip() + f" — {len(hits)} found:"
    return head + "\n" + "\n".join(lines) if lines else \
        f"No {label.lower()} {filt} found.".replace("  ", " ")


def duplicate_files(roots=None, limit=20):
    by_size = {}
    for dirpath, _dirs, filenames in _walk(roots):
        for name in filenames:
            path = dirpath / name
            try:
                by_size.setdefault(path.stat().st_size, []).append(path)
            except OSError:
                pass
    groups = []
    for size, paths in by_size.items():
        if size == 0 or len(paths) < 2:
            continue
        by_hash = {}
        for path in paths:
            try:
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
            except OSError:
                continue
            by_hash.setdefault(digest, []).append(str(path))
        for same in by_hash.values():
            if len(same) > 1:
                groups.append((size, same))
    if not groups:
        return "No duplicate files found (same size and same content)."
    lines = [f"{len(groups)} duplicate group(s) — nothing deleted, "
             "deleting always needs your approval:"]
    for size, same in groups[:limit]:
        lines.append(f"\n{size:,} bytes × {len(same)}:")
        lines.extend("  " + p for p in same)
    return "\n".join(lines)


def biggest_folders(roots=None, limit=10):
    sizes = {}
    for dirpath, _dirs, filenames in _walk(roots):
        total = 0
        for name in filenames:
            try:
                total += (dirpath / name).stat().st_size
            except OSError:
                pass
        for parent in [dirpath, *dirpath.parents]:
            sizes[parent] = sizes.get(parent, 0) + total
            if roots and parent in [Path(r) for r in roots]:
                break
    ranked = sorted(sizes.items(), key=lambda kv: kv[1], reverse=True)
    lines = ["Biggest folders:"]
    for path, size in ranked[:limit]:
        lines.append(f"{size / 1e9:.2f} GB  {path}")
    return "\n".join(lines)


COMMON_MISSPELLINGS = {
    "teh": "the", "recieve": "receive", "adress": "address",
    "seperate": "separate", "occured": "occurred", "enviroment": "environment",
    "goverment": "government", "accomodate": "accommodate",
    "definately": "definitely", "neccessary": "necessary",
    "untill": "until", "wich": "which", "thier": "their",
    "freind": "friend", "libary": "library", "publich": "publish",
    "calender": "calendar", "existance": "existence",
    "independant": "independent", "occassion": "occasion",
    "posession": "possession", "refering": "referring",
    "rember": "remember", "tomorow": "tomorrow", "writen": "written",
}

DICTIONARY = {
    "automoto": "Mewlith's assistant built into MewOS; it controls every tool, with approvals and an activity log.",
    "mewos": "Mewlith's operating system, Linux-based, with AutoMoto built in.",
    "mewlith": "The project/company behind MewOS and AutoMoto — Build. Automate. Evolve.",
    "browser": "A program for opening websites, such as MewPaw.",
    "file": "A named collection of data stored on the computer, such as a document or photo.",
    "folder": "A container that holds files and other folders.",
    "download": "Copying something from the internet or another computer onto this one.",
    "upload": "Sending something from this computer to the internet or another computer.",
    "password": "A secret word or phrase that proves it is you when signing in.",
    "backup": "A spare copy of your files kept somewhere safe, so you can restore them if something breaks.",
    "update": "A newer version of software that fixes problems or adds features.",
    "wifi": "Wireless networking that connects devices to the internet without cables.",
    "bluetooth": "Short-range wireless for nearby devices such as headphones and keyboards.",
    "battery": "The rechargeable power store inside a laptop or phone.",
    "storage": "Space on the drive where files and programs are kept.",
    "memory": "Fast temporary workspace (RAM) the computer uses while programs run.",
    "processor": "The chip (CPU) that carries out instructions and calculations.",
    "screenshot": "A picture of what is on the screen.",
    "clipboard": "Temporary holding place for copied text or pictures, ready to paste.",
    "website": "Pages on the internet under one address, such as mewlith.com.",
    "email": "Electronic mail sent over the internet.",
    "account": "Your personal sign-in for a service, usually a name plus password.",
    "settings": "Options that control how something looks and behaves.",
    "privacy": "Keeping your personal information under your own control.",
    "security": "Protection against unauthorised access, damage or theft.",
    "encryption": "Scrambling information so only someone with the key can read it.",
    "virus": "Harmful software that spreads and damages or steals.",
    "app": "A program designed for a particular job.",
    "video": "Moving pictures, usually with sound.",
    "photo": "A still picture taken by a camera.",
    "document": "A file containing text, such as a letter or report.",
    "spreadsheet": "A grid of rows and columns for numbers and calculations.",
    "presentation": "Slides shown to an audience to explain something.",
    "calendar": "A system for organising days, dates and events.",
    "reminder": "A note that prompts you to do something at a time.",
    "timer": "A countdown that alerts you when the time runs out.",
    "volume": "How loud the sound is.",
    "brightness": "How bright the screen light is.",
    "keyboard": "The keys used for typing.",
    "mouse": "A hand-held pointer for moving and clicking on screen.",
    "screen": "The display surface showing pictures and text.",
    "printer": "A machine that puts documents and pictures onto paper.",
    "network": "Computers connected together to share information.",
    "internet": "The worldwide network connecting computers and services.",
    "cloud": "Storage and services on remote computers reached over the internet.",
    "server": "A computer that provides services or files to other computers.",
    "database": "An organised store of information that can be searched.",
    "code": "Instructions written for a computer in a programming language.",
    "bug": "A mistake in software that makes it behave wrongly.",
    "feature": "Something a program can do.",
    "version": "A particular release of software, such as 0.1.1.",
    "licence": "Permission terms saying how software or work may be used.",
    "module": "A separate part of MewOS that updates on its own.",
    "registry": "Mewlith's signed list of tested module versions devices update from.",
    "rollback": "Returning to the previous working version after a problem.",
    "approval": "Your explicit yes before AutoMoto sends, pays, deletes or publishes.",
    "undo": "Reversing the last action to put things back as they were.",
    "search": "Looking through information to find what matches.",
    "calculate": "Working out a number using mathematics.",
    "percent": "Parts per hundred; 2% of 100 is 2.",
    "fraction": "Part of a whole, such as one half or three quarters.",
    "dictionary": "A book or list explaining what words mean.",
    "grammar": "The rules for how words form correct sentences.",
    "spell": "Writing a word with the correct letters in the correct order.",
}

SITES = {
    "youtube": "https://www.youtube.com", "bbc": "https://www.bbc.co.uk",
    "github": "https://github.com", "mewlith": "https://mewlith.com",
    "google": "https://www.google.com", "wikipedia": "https://en.wikipedia.org",
    "amazon": "https://www.amazon.co.uk", "ebay": "https://www.ebay.co.uk",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "x": "https://x.com", "twitter": "https://x.com",
    "reddit": "https://www.reddit.com", "netflix": "https://www.netflix.com",
    "gmail": "https://mail.google.com",
    "outlook": "https://outlook.live.com",
    "whatsapp": "https://web.whatsapp.com",
    "maps": "https://www.google.com/maps",
    "weather": "https://www.bbc.co.uk/weather",
    "news": "https://www.bbc.co.uk/news",
}


def spell_grammar(q):
    low = q.lower()
    m = re.match(r"(?:how do you spell|spell|spelling of)\s+(\w+)", low)
    if m:
        word = m.group(1)
        if word in COMMON_MISSPELLINGS:
            return f"'{word}' is spelled {COMMON_MISSPELLINGS[word]}."
        return f"{word} — that spelling looks right in my small offline list."
    m = re.match(r"(?:fix grammar|grammar check|check grammar)[:\s]+(.+)",
                 q, re.I | re.S)
    if m:
        text = m.group(1).strip()
        fixed = text
        for wrong, right in COMMON_MISSPELLINGS.items():
            fixed = re.sub(rf"\b{wrong}\b", right, fixed, flags=re.I)
        fixed = re.sub(r"\s+", " ", fixed)
        fixed = re.sub(r"\bi\b", "I", fixed)
        if fixed:
            fixed = fixed[0].upper() + fixed[1:]
        if fixed and fixed[-1] not in ".!?":
            fixed += "."
        return f"Basic grammar fix (offline):\n{fixed}"
    return None


def define_word(q):
    m = re.match(r"(?:define|meaning of|what does)\s+(\w+)"
                 r"(?:\s+mean)?\??$", q.lower().strip())
    if not m:
        return None
    word = m.group(1)
    if word in DICTIONARY:
        return f"{word}: {DICTIONARY[word]}"
    return (f"'{word}' is not in my small offline dictionary yet. "
            "Say 'search the web for define " + word + "' for a full "
            "definition — I will not invent one.")


def wifi_battery_status():
    parts = []
    for cap in Path("/sys/class/power_supply").glob("BAT*/capacity"):
        try:
            status = ""
            sfile = cap.parent / "status"
            if sfile.exists():
                status = " (" + sfile.read_text().strip() + ")"
            parts.append(f"Battery {cap.read_text().strip()}%{status}.")
        except OSError:
            pass
    if not parts:
        parts.append("No battery found — this looks like a desktop or VM.")
    wifi = "Wi-Fi status not readable here."
    try:
        lines = Path("/proc/net/wireless").read_text().splitlines()
        if len(lines) > 2:
            wifi = "Wi-Fi interface present: " + lines[2].split(":")[0].strip() + "."
    except OSError:
        pass
    parts.append(wifi)
    return " ".join(parts)


# ---------------------------------------------------------------- main answer
def _result(kind, text, action=None, undo="nothing changed, no undo needed"):
    return {"kind": kind, "text": text, "action": action, "undo": undo}


def answer(text, roots=None, store_dir=None, now=None, today=None,
           config_path=None, log=True):
    """Answer one typed task deterministically. Returns dict with
    kind, text, optional action (open-url / open-tool), undo text."""
    q = normalise_phrasing(text or "")
    low = q.lower()
    if not q:
        return _result("empty", "Type a task, a calculation, or a question.")

    def done(result):
        try:
            store_h = load_store(store_dir)
            store_h["history"] = (store_h["history"] + [q])[-50:]
            ctx = store_h.get("context", {})
            ctx["last_kind"] = result["kind"]
            m_place = re.search(r"(?:time|clock)(?: is it)? (?:in|at) (.+)",
                                low)
            if m_place:
                ctx["last_place"] = m_place.group(1).strip().rstrip("?.!")
            store_h["context"] = ctx
            save_store(store_h, store_dir)
        except Exception:
            pass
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


    # Level 1+ : follow-up context, suggestions
    store_ctx = load_store(store_dir)
    if low in ("suggestions", "search history", "my history",
               "recent searches"):
        hist = store_ctx["history"]
        sugg = []
        for h in reversed(hist):
            if h not in sugg:
                sugg.append(h)
        return done(_result("history", "Recent tasks (tap/type to repeat):\n"
                            + ("\n".join(sugg[:10]) if sugg else "None yet.")))
    m = re.match(r"(?:and\s+)?in\s+(.+?)\??$", low)
    if m and store_ctx.get("context", {}).get("last_kind") == "world-clock":
        out = world_clock(m.group(1), now=now)
        if out:
            return done(_result("world-clock", out))
    if re.match(r"suggest\s+(.+)", low):
        prefix = re.match(r"suggest\s+(.+)", low).group(1)
        sugg = [h for h in reversed(store_ctx["history"])
                if prefix in h.lower()][:10]
        return done(_result("history", "Suggestions:\n" +
                            ("\n".join(sugg) if sugg else "None yet.")))

    # Level 1+ : spell/grammar, define, clipboard, screenshot, controls
    if (out := spell_grammar(q)):
        return done(_result("spell-grammar", out))
    if (out := define_word(q)):
        return done(_result("define", out))
    m = re.match(r"copy\s+(.+?)\s+to (?:the )?clipboard", q, re.I)
    if m:
        return done(_result("clipboard",
                            f"Copied to clipboard: {m.group(1)}",
                            action={"type": "clipboard-copy",
                                    "text": m.group(1)},
                            undo="copy something else to replace it"))
    if re.search(r"what(?:'s| is) on (?:the )?clipboard|show clipboard", low):
        return done(_result("clipboard", "Reading your clipboard…",
                            action={"type": "clipboard-read"},
                            undo="nothing changed"))
    if re.search(r"\b(screenshot|screen shot|capture (?:the )?screen)\b", low):
        return done(_result("screenshot", "Taking a screenshot…",
                            action={"type": "screenshot"},
                            undo="delete the screenshot file to undo"))
    m = re.search(r"(?:set\s+)?volume\s+(?:to\s+)?(\d{1,3})\s*%?", low)
    if m or re.search(r"\b(mute|unmute|volume up|volume down|louder|quieter)\b", low):
        level = int(m.group(1)) if m else None
        return done(_result("volume",
                            f"Setting volume to {level}%…" if level is not None
                            else "Adjusting volume…",
                            action={"type": "volume", "level": level,
                                    "task": low},
                            undo="set the volume back to undo"))
    m = re.search(r"(?:set\s+)?brightness\s+(?:to\s+)?(\d{1,3})\s*%?", low)
    if m or re.search(r"\b(brightness up|brightness down|brighter|dimmer)\b", low):
        level = int(m.group(1)) if m else None
        return done(_result("brightness",
                            f"Setting brightness to {level}%…" if level is not None
                            else "Adjusting brightness…",
                            action={"type": "brightness", "level": level,
                                    "task": low},
                            undo="set the brightness back to undo"))
    if re.search(r"\b(wi-?fi|battery) (status|level|percent)\b", low) or \
            low in ("wifi", "wi-fi", "battery"):
        return done(_result("system", wifi_battery_status()))

    # Level 1+ : money maths, powers, fractions (before plain percent)
    if (out := money_maths(q)):
        return done(_result("money-maths", out))

    # Level 1+ : time difference, date arithmetic
    m = re.search(r"time difference between\s+(.+?)\s+and\s+(.+)", low) or \
        re.search(r"how many hours (?:ahead|behind) is\s+(.+?)\s+"
                  r"(?:than|from)\s+(.+)", low)
    if m:
        a, b = m.group(1), m.group(2)
        out = time_difference(a, b, now=now) or time_difference(b, a, now=now)
        if out:
            return done(_result("time-difference", out))
    if (out := date_arithmetic(q, today=today)):
        return done(_result("date", out))

    # Level 1+ : duplicates, biggest folders, filtered search
    if re.search(r"\bduplicate", low):
        return done(_result("duplicates", duplicate_files(roots)))
    if re.search(r"biggest folders|what(?:'s| is) taking (?:up )?"
                 r"(?:the )?space|largest folders", low):
        return done(_result("storage", biggest_folders(roots)))
    if (out := filtered_search(q, roots, today=today)):
        return done(_result("filtered-search", out))

    # Level 1+ : open website by name
    m = re.match(r"open\s+(?:the\s+)?([a-z0-9.-]+)(?:\s+website)?$", low)
    if m and (m.group(1) in SITES or "." in m.group(1)):
        site = m.group(1)
        url = SITES.get(site, "https://" + site)
        return done(_result("open-website",
                            f"Opening {site} in your default browser: {url}",
                            action={"type": "open-url", "url": url},
                            undo="close the browser tab to undo"))

    # 2 percentages, then 1 calculations
    if (text_out := percent_answer(q)):
        return done(_result("percent", text_out))
    calc_q = re.sub(r"^(calculate|calc)\s+", "", low)
    calc_q = words_to_numbers(calc_q)
    calc_q = re.sub(r"\bplus\b", "+", calc_q)
    calc_q = re.sub(r"\bminus\b", "-", calc_q)
    calc_q = re.sub(r"\btimes\b", "*", calc_q)
    calc_q = re.sub(r"\bdivided by\b", "/", calc_q)
    calc_q = re.sub(r"\bmultiplied by\b", "*", calc_q)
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
    "Natural phrasing (tell me / what's / how much is)",
    "Word maths (twenty five plus three)",
    "Fractions, square, root and powers",
    "Tip, discount, VAT and split bill",
    "Date and time arithmetic",
    "More countries and cities, time difference",
    "More unit conversions (stone, pints, acres, mph, time)",
    "File filters: today, large, PDF, images, videos",
    "Image search by dimensions and date",
    "Duplicate finder (never deletes without approval)",
    "Biggest folders / what is taking space",
    "Basic spell and grammar fix offline",
    "Define words from a small offline dictionary",
    "Clipboard copy and read",
    "Screenshot",
    "Volume and brightness control",
    "Wi-Fi and battery status",
    "Open website by name",
    "Search history and suggestions",
    "Follow-up context (and in Paris?)",
]
