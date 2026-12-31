#!/usr/bin/env python3
"""AutoMoto control logic — pure, testable, no GUI.

AutoMoto controls every Mewlith tool in MewOS: file search, web
search, building, creating, chatting, everything. Voice is only an
option inside AutoMoto, never the main control. Sending, paying,
deleting, publishing and system changes always need approval first.
Every action goes in a plain-English activity log with undo where safe.
"""
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import quote_plus

# Every internal AutoMoto/Mewlith tool. Each one also has its own
# Start/launcher shortcut outside AutoMoto (desktop/apps/*.desktop),
# so no tool is trapped inside the assistant.
TOOLS = [
    # id, shown name, desktop entry, what it does in plain English
    ("documents", "Document Studio", "mew-documents.desktop",
     "Write and edit documents, sheets and slides"),
    ("visual", "Visual Studio", "mew-visual.desktop",
     "Make and edit pictures and videos"),
    ("developer", "Developer Studio", "mew-developer.desktop",
     "Build apps and websites"),
    ("files", "Mew Files", "mew-files.desktop",
     "Browse your files and folders"),
    ("file-search", "File Search", "mew-file-search.desktop",
     "Find a file by name"),
    ("mewpaw", "MewPaw Browser", "mewpaw.desktop",
     "Browse the web safely"),
    ("web-search", "Web Search", "mew-web-search.desktop",
     "Search the web"),
    ("chat", "Chat", "mew-chat.desktop",
     "Chat with AutoMoto"),
    ("media", "Mew Media Player", "mew-media.desktop",
     "Watch videos and listen to music"),
    ("automoto", "AutoMoto", "automoto.desktop",
     "Ask AutoMoto to do a task"),
    ("settings", "Mew Settings", "mew-settings.desktop",
     "Change theme, layout and options"),
    ("backup", "Backup", "mew-backup.desktop",
     "Back up to your own cloud"),
    ("updates", "Update Centre", "mew-update-centre.desktop",
     "See and install module updates"),
    ("welcome", "Welcome to MewOS", "mew-welcome.desktop",
     "First-steps tour"),
]
TOOL_IDS = [t[0] for t in TOOLS]

# Actions that always wait for the user's approval first.
APPROVAL_WORDS = {
    "send": "sending something",
    "pay": "paying",
    "delete": "deleting",
    "remove": "deleting",
    "publish": "publishing",
    "install": "a system change",
    "uninstall": "a system change",
    "update": "a system change",
    "restart": "a system change",
    "shutdown": "a system change",
    "shut down": "a system change",
}


def needs_approval(text):
    """Return plain-English reason if this task needs approval, else None."""
    low = " " + re.sub(r"[^a-z ]", " ", (text or "").lower()) + " "
    for word, reason in APPROVAL_WORDS.items():
        if f" {word} " in low or f" {word}s " in low:
            return reason
    return None


def classify_command(text):
    """Work out what a typed task asks for. Returns (kind, detail).

    kind: file-search, web-search, open-tool, chat, approval, empty.
    Deterministic rules first — no model needed, nothing faked.
    """
    q = (text or "").strip()
    if not q:
        return ("empty", "")
    reason = needs_approval(q)
    if reason:
        return ("approval", reason)
    low = q.lower()
    m = re.match(r"(?:find|search for|locate)\s+(?:file\s+|files\s+)?(.+)", low)
    if m and ("file" in low or "." in m.group(1)):
        return ("file-search", m.group(1).strip())
    m = re.match(r"(?:search(?: the web| online)? for|google|look up)\s+(.+)", low)
    if m:
        return ("web-search", m.group(1).strip())
    for tool_id, name, _entry, _what in TOOLS:
        if low in (f"open {name.lower()}", name.lower(),
                   f"open {tool_id}", tool_id):
            return ("open-tool", tool_id)
    if low.startswith(("build ", "create ", "make ")):
        return ("open-tool", "developer" if "app" in low or "website" in low
                else "visual" if any(w in low for w in
                                     ("video", "picture", "image", "logo"))
                else "documents")
    return ("chat", q)


def find_files(query, roots=None, limit=50):
    """Find files by name under the user's folders. Read-only."""
    roots = roots or [Path.home()]
    needle = (query or "").lower()
    hits = []
    skip = {".cache", ".local", ".config", "snap", ".mozilla"}
    for root in roots:
        root = Path(root)
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames
                           if d not in skip and not d.startswith(".")]
            for name in filenames:
                if needle in name.lower():
                    hits.append(str(Path(dirpath) / name))
                    if len(hits) >= limit:
                        return hits
    return hits


def web_search_url(query):
    return "https://duckduckgo.com/?q=" + quote_plus(query or "")


def activity_log_path():
    base = Path(os.environ.get("XDG_STATE_HOME",
                               Path.home() / ".local" / "state"))
    return base / "mewos" / "automoto-activity.log"


def log_activity(action, detail="", undo=""):
    """Plain-English activity log entry. Undo text where safe."""
    path = activity_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {"time": time.strftime("%Y-%m-%d %H:%M:%S"),
             "action": action, "detail": detail, "undo": undo}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")
    return entry


def read_activity(limit=50):
    path = activity_log_path()
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out = []
    for line in lines[-limit:]:
        try:
            e = json.loads(line)
            text = f"{e['time']} — {e['action']}"
            if e.get("detail"):
                text += f": {e['detail']}"
            if e.get("undo"):
                text += f"  (Undo: {e['undo']})"
            out.append(text)
        except Exception:
            out.append(line)
    return out


def voice_enabled(config_path=None):
    """Voice is an option inside AutoMoto, off by default."""
    path = Path(config_path or
                Path.home() / ".config" / "mewos" / "automoto.json")
    try:
        return bool(json.loads(path.read_text()) .get("voice", False))
    except Exception:
        return False


def set_voice(enabled, config_path=None):
    path = Path(config_path or
                Path.home() / ".config" / "mewos" / "automoto.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    try:
        data = json.loads(path.read_text())
    except Exception:
        pass
    data["voice"] = bool(enabled)
    path.write_text(json.dumps(data, indent=2))
    return data["voice"]
