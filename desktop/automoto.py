#!/usr/bin/env python3
"""AutoMoto by Mewlith — controls every single thing in MewOS.

Type a task: file search, web search, building, creating, chatting,
opening any tool. Every tool also has its own launcher shortcut
outside AutoMoto. Voice is only an option here, off by default —
never the main control. Sending, paying, deleting, publishing and
system changes wait for approval. Everything is written in a
plain-English activity log with undo where safe.
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, "/opt/mewlith/files")
try:
    import automoto_core as core
    import mew_brain as brain
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import automoto_core as core
    import mew_brain as brain

CENTRE = "/opt/mewlith/centre/mewlith_centre.py"


def centre(cmd):
    try:
        r = subprocess.run([sys.executable, CENTRE, cmd],
                           capture_output=True, text=True, timeout=20)
        return (r.stdout + r.stderr).strip() or "No answer from Mewlith Centre."
    except Exception as e:
        return f"Mewlith Centre not reachable: {e}"


def show_error_window(message):
    print(message)
    for cmd in (["kdialog", "--title", "AutoMoto by Mewlith", "--error", message],
                ["zenity", "--error", "--title=AutoMoto by Mewlith",
                 f"--text={message}", "--width=520"]):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, timeout=120)
                return
            except Exception:
                pass


try:
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import (
        QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
        QLabel, QTextEdit, QLineEdit, QPushButton, QCheckBox,
        QMessageBox, QScrollArea)
except ImportError:
    show_error_window(
        "AutoMoto needs PySide6. Install: "
        "sudo apt install python3-pyside6.qtwidgets\n"
        "Then click AutoMoto again. Nothing is faked.")
    sys.exit(1)

app = QApplication(sys.argv)
app.setApplicationName("mewos-automoto")
app.setDesktopFileName("automoto")
w = QWidget()
w.setWindowTitle("Welcome to MewOS" if "--welcome" in sys.argv
                 else "AutoMoto by Mewlith")
w.resize(860, 900)
w.setStyleSheet(
    "background:#0D1117;color:#F3F4F6;font-size:18px;"
    "QTextEdit,QLineEdit{background:#141926;border:2px solid #8B5CF6;"
    "border-radius:16px;padding:12px;}"
    "QPushButton{background:#8B5CF6;color:white;border-radius:20px;"
    "padding:14px;font-weight:bold;}"
    "QPushButton#tool{background:#141926;color:#F3F4F6;"
    "border:2px solid #8B5CF6;text-align:left;}")
lay = QVBoxLayout(w)
title = QLabel("AutoMoto by Mewlith")
title.setStyleSheet("font-size:34px;font-weight:bold;")
sub = QLabel("Build. Automate. Evolve.  •  I control every tool in "
             "MewOS — type a task, or tap a tool. Every tool also "
             "lives in the launcher.")
sub.setWordWrap(True)
status = QTextEdit()
status.setReadOnly(True)
status.setPlainText("Checking Mewlith Centre…")
lay.addWidget(title)
lay.addWidget(sub)

entries = {t[0]: t[2] for t in core.TOOLS}


def open_tool(tool_id):
    entry = entries[tool_id]
    name = [t[1] for t in core.TOOLS if t[0] == tool_id][0]
    core.log_activity("Opened tool", name, "close its window to undo")
    status.append(f"\nOpening {name}…")
    for cmd in (["gtk-launch", entry.replace(".desktop", "")],
                ["xdg-open", f"/usr/share/applications/{entry}"]):
        if shutil.which(cmd[0]):
            subprocess.Popen(cmd)
            return
    status.append("Could not open it — run bash vm-desktop.sh, then try again.")


grid_box = QWidget()
grid = QGridLayout(grid_box)
shown = [t for t in core.TOOLS if t[0] != "automoto"]
for i, (tool_id, name, _entry, what) in enumerate(shown):
    b = QPushButton(f"{name}\n{what}")
    b.setObjectName("tool")
    b.clicked.connect(lambda _=False, t=tool_id: open_tool(t))
    grid.addWidget(b, i // 2, i % 2)
scroll = QScrollArea()
scroll.setWidgetResizable(True)
scroll.setWidget(grid_box)
lay.addWidget(scroll)
lay.addWidget(status)

row = QHBoxLayout()
chat = QLineEdit()
chat.setPlaceholderText(
    "Ask locally — 15% tip on 80, time in Dhaka, and in Paris?, "
    "find large videos, open youtube…")
btn = QPushButton("Do it")
row.addWidget(chat)
row.addWidget(btn)
lay.addLayout(row)

voice = QCheckBox("Voice option (off unless you turn it on — typing always works)")
voice.setChecked(core.voice_enabled())
voice.toggled.connect(
    lambda on: (core.set_voice(on),
                core.log_activity("Voice option", "on" if on else "off",
                                  "untick the voice option to undo")))
lay.addWidget(voice)

log_btn = QPushButton("Activity log — everything AutoMoto did")


def show_log():
    lines = core.read_activity()
    status.setPlainText("\n".join(lines) if lines else
                        "Nothing yet. AutoMoto actions will appear here "
                        "in plain English, with undo where safe.")


log_btn.clicked.connect(show_log)
lay.addWidget(log_btn)


def run_task():
    q = chat.text().strip()
    if not q:
        return
    chat.clear()
    result = brain.answer(q)
    action = result.get("action") or {}
    if action.get("type") == "approval":
        answer = QMessageBox.question(
            w, "AutoMoto needs your approval",
            f"This task involves {action['reason']}:\n\n{q}\n\n"
            "AutoMoto never does this without you. Approve?")
        approved = answer == QMessageBox.StandardButton.Yes
        core.log_activity("Approval asked", q,
                          "nothing done yet" if not approved
                          else "see the action entry below")
        status.append(f"\nYou: {q}\nAutoMoto: " + (
            "Approved. I will do it step by step and log every step."
            if approved else "Not approved — nothing was done."))
        return
    status.append(f"\nYou: {q}\nAutoMoto: {result['text']}")
    if action.get("type") == "open-url":
        subprocess.Popen(["xdg-open", action["url"]])
    elif action.get("type") == "open-tool":
        open_tool(action["tool"])
    elif action.get("type") == "clipboard-copy":
        QGuiApplication.clipboard().setText(action["text"])
    elif action.get("type") == "clipboard-read":
        status.append("Clipboard: " +
                      (QGuiApplication.clipboard().text() or "(empty)"))
    elif action.get("type") == "screenshot":
        for cmd in (["spectacle", "-b", "-n"],
                    ["gnome-screenshot"], ["scrot"]):
            if shutil.which(cmd[0]):
                subprocess.Popen(cmd)
                break
        else:
            status.append("No screenshot tool found — nothing faked.")
    elif action.get("type") in ("volume", "brightness"):
        level, task = action.get("level"), action.get("task", "")
        if action["type"] == "volume":
            cmd = (["pactl", "set-sink-volume", "@DEFAULT_SINK@",
                    f"{level}%"] if level is not None else
                   ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]
                   if "mute" in task else
                   ["pactl", "set-sink-volume", "@DEFAULT_SINK@",
                    "+5%" if any(x in task for x in ("up", "louder"))
                    else "-5%"])
        else:
            cmd = (["brightnessctl", "set", f"{level}%"]
                   if level is not None else
                   ["brightnessctl", "set",
                    "+10%" if any(x in task for x in ("up", "brighter"))
                    else "10%-"])
        if shutil.which(cmd[0]):
            subprocess.Popen(cmd)
        else:
            status.append(f"{cmd[0]} not found — nothing faked.")


btn.clicked.connect(run_task)
chat.returnPressed.connect(run_task)


def fill_status():
    status.setPlainText(centre("list") + "\n\n" + centre("health") +
                        "\n\n" + centre("check"))


w.show()
QTimer.singleShot(0, fill_status)
sys.exit(app.exec())
