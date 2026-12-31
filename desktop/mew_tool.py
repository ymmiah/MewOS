#!/usr/bin/env python3
"""One visible window per Mewlith tool that has no full app yet.

Visual Studio, Chat, Backup, Update Centre, File Search and Web
Search each open their own window from the launcher — never silent,
never faked. File/web search and Update Centre do real work now;
the rest say plainly what is coming as its own module.
"""
import shutil
import subprocess
import sys

sys.path.insert(0, "/opt/mewlith/files")
try:
    import automoto_core as core
except ImportError:  # running from the repo checkout
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import automoto_core as core

CENTRE = "/opt/mewlith/centre/mewlith_centre.py"

TITLES = {
    "visual": "Visual Studio by Mewlith",
    "chat": "Chat with AutoMoto",
    "backup": "Backup by Mewlith",
    "updates": "Update Centre by Mewlith",
    "file-search": "File Search by Mewlith",
    "web-search": "Web Search by Mewlith",
}
BODIES = {
    "visual": "Make and edit pictures and videos here.\n\n"
              "The full Visual Studio arrives as its own module and "
              "updates alone. Mew Media Player already plays your "
              "videos — open it from the dock. Nothing is faked.",
    "chat": "Chat with AutoMoto here.\n\n"
            "Full chat arrives with Mewlith Core. AutoMoto can already "
            "search files, search the web and open every tool — type a "
            "task in AutoMoto. I will not fake an answer.",
    "backup": "Back up to your own cloud — OneDrive, Google Drive, "
              "Dropbox, Nextcloud or a USB drive.\n\n"
              "Your cloud, your key: files are encrypted on this "
              "device before upload, and Mewlith can never read them. "
              "The Backup module is coming; nothing is uploaded now.",
}


def show_error_window(message):
    print(message)
    for cmd in (["kdialog", "--title", "MewOS by Mewlith",
                 "--error", message],
                ["zenity", "--error", "--title=MewOS by Mewlith",
                 f"--text={message}", "--width=520"]):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, timeout=120)
                return
            except Exception:
                pass


try:
    from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout,
                                   QLabel, QTextEdit, QLineEdit,
                                   QPushButton, QListWidget)
except ImportError:
    show_error_window(
        "This Mewlith tool needs PySide6. Install: "
        "sudo apt install python3-pyside6.qtwidgets\n"
        "Then click it again. Nothing is faked.")
    sys.exit(1)

tool = sys.argv[1] if len(sys.argv) > 1 else "visual"
if tool not in TITLES:
    tool = "visual"

app = QApplication(sys.argv)
app.setApplicationName(f"mew-{tool}")
app.setDesktopFileName(f"mew-{tool}" if tool != "updates"
                       else "mew-update-centre")
w = QWidget()
w.setWindowTitle(TITLES[tool])
w.resize(720, 620)
w.setStyleSheet(
    "background:#0D1117;color:#F3F4F6;font-size:18px;"
    "QTextEdit,QLineEdit,QListWidget{background:#141926;"
    "border:2px solid #8B5CF6;border-radius:16px;padding:12px;}"
    "QPushButton{background:#8B5CF6;color:white;border-radius:20px;"
    "padding:14px;font-weight:bold;}")
lay = QVBoxLayout(w)
title = QLabel(TITLES[tool])
title.setStyleSheet("font-size:32px;font-weight:bold;")
lay.addWidget(title)

if tool in ("file-search", "web-search"):
    box = QLineEdit()
    box.setPlaceholderText("Type a file name…" if tool == "file-search"
                           else "Type what to search the web for…")
    results = QListWidget()
    btn = QPushButton("Search")

    def run_search():
        q = box.text().strip()
        results.clear()
        if not q:
            results.addItem("Type something first.")
            return
        if tool == "file-search":
            hits = core.find_files(q)
            core.log_activity("File search", q,
                              "nothing changed, no undo needed")
            if hits:
                results.addItems(hits)
            else:
                results.addItem(f"No file with '{q}' in its name "
                                "was found in your folders.")
        else:
            url = core.web_search_url(q)
            core.log_activity("Web search", q,
                              "close the browser tab to undo")
            results.addItem(f"Opening in your browser: {url}")
            subprocess.Popen(["xdg-open", url])
    btn.clicked.connect(run_search)
    box.returnPressed.connect(run_search)
    for x in (box, btn, results):
        lay.addWidget(x)
elif tool == "updates":
    status = QTextEdit()
    status.setReadOnly(True)
    status.setPlainText("Checking Mewlith Centre…")
    lay.addWidget(status)
    btn = QPushButton("Check again")

    def check():
        out = []
        for cmd in ("list", "check", "health"):
            try:
                r = subprocess.run([sys.executable, CENTRE, cmd],
                                   capture_output=True, text=True,
                                   timeout=20)
                out.append((r.stdout + r.stderr).strip())
            except Exception as e:
                out.append(f"Mewlith Centre not reachable: {e}")
        status.setPlainText("\n\n".join(out))
        core.log_activity("Update check", "viewed module updates",
                          "nothing changed, no undo needed")
    btn.clicked.connect(check)
    lay.addWidget(btn)
    from PySide6.QtCore import QTimer
    QTimer.singleShot(0, check)
else:
    body = QTextEdit()
    body.setReadOnly(True)
    body.setPlainText(BODIES[tool])
    lay.addWidget(body)
    if tool == "chat":
        box = QLineEdit()
        box.setPlaceholderText("Type a message…")
        btn = QPushButton("Send")

        def send():
            q = box.text().strip()
            if q:
                body.append(f"\nYou: {q}\nAutoMoto: Full chat arrives "
                            "with Mewlith Core — I will not fake an "
                            "answer. Try a task in AutoMoto instead.")
                box.clear()
        btn.clicked.connect(send)
        box.returnPressed.connect(send)
        lay.addWidget(box)
        lay.addWidget(btn)

w.show()
sys.exit(app.exec())
