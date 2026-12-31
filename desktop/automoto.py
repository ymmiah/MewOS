#!/usr/bin/env python3
"""AutoMoto by Mewlith — desktop panel. Centre status real, model honest placeholder."""
import shutil
import subprocess
import sys
CENTRE = "/opt/mewlith/centre/mewlith_centre.py"
def centre(cmd):
    try:
        r = subprocess.run([sys.executable, CENTRE, cmd], capture_output=True, text=True, timeout=20)
        return (r.stdout + r.stderr).strip() or "No answer from Mewlith Centre."
    except Exception as e:
        return f"Mewlith Centre not reachable: {e}"
def show_error_window(message):
    """Visible error, never silent: dock entries use Terminal=false, so a
    printed message is a click that shows nothing."""
    print(message)
    for cmd in (["kdialog", "--title", "AutoMoto by Mewlith",
                 "--error", message],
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
    from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QTextEdit, QLineEdit, QPushButton
except ImportError:
    show_error_window(
        "AutoMoto needs PySide6. Install: "
        "sudo apt install python3-pyside6.qtwidgets\n"
        "Then click AutoMoto again. Nothing is faked.")
    sys.exit(1)
app = QApplication(sys.argv); app.setApplicationName("mewos-automoto"); app.setDesktopFileName("automoto")
w = QWidget(); w.setWindowTitle("Welcome to MewOS" if "--welcome" in sys.argv else "AutoMoto by Mewlith"); w.resize(640, 760)
w.setStyleSheet("background:#0D1117;color:#F3F4F6;font-size:18px;"
                "QTextEdit,QLineEdit{background:#141926;border:2px solid #8B5CF6;border-radius:16px;padding:12px;}"
                "QPushButton{background:#8B5CF6;color:white;border-radius:20px;padding:14px;font-weight:bold;}")
lay = QVBoxLayout(w)
title = QLabel("AutoMoto by Mewlith"); title.setStyleSheet("font-size:34px;font-weight:bold;")
sub = QLabel("Build. Automate. Evolve.  •  Mewlith Centre connected")
status = QTextEdit(); status.setReadOnly(True)
# Window first: a click must show something at once, not after the
# Centre checks (each can take up to its 20s timeout).
status.setPlainText("Checking Mewlith Centre…")
def fill_status():
    status.setPlainText(centre("list") + "\n\n" + centre("health") + "\n\n" + centre("check"))
chat = QLineEdit(); chat.setPlaceholderText("Ask AutoMoto… (model coming with Mewlith Core)")
btn = QPushButton("Send")
def send():
    q = chat.text().strip()
    if q:
        status.append(f"\nYou: {q}\nAutoMoto: I can see Mewlith Centre and your modules above. "
                      "Full chat arrives with Mewlith Core — I will not fake an answer.")
        chat.clear()
btn.clicked.connect(send); chat.returnPressed.connect(send)
for x in (title, sub, status, chat, btn): lay.addWidget(x)
w.show()
QTimer.singleShot(0, fill_status)
sys.exit(app.exec())
