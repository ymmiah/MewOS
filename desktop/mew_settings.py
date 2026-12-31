#!/usr/bin/env python3
"""Mew Settings by Mewlith — theme pack switcher, one tap changes all."""
import os
import subprocess
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/opt/mewlith/files")
from mew_theme import PACKS, load_theme, show_error_window, stylesheet  # noqa: E402
try:
    from mew_layout import LAYOUTS, apply_layout, current as current_layout
except Exception:
    LAYOUTS = {}; apply_layout = None; current_layout = lambda: 'hybrid'


def main():
    try:
        from PySide6.QtWidgets import (QApplication, QLabel, QPushButton,
                                       QVBoxLayout, QWidget)
    except ImportError:
        show_error_window(
            "Mew Settings by Mewlith",
            "Mew Settings needs PySide6. Install: "
            "sudo apt install python3-pyside6.qtwidgets\n"
            "Or switch by command: mewos-theme violet-glass")
        return 1
    app = QApplication(sys.argv); app.setApplicationName("mew-settings"); app.setDesktopFileName("mew-settings")
    win = QWidget(); win.setWindowTitle("Mew Settings by Mewlith")
    win.resize(560, 620)
    lay = QVBoxLayout(win)
    title = QLabel("Make it yours"); title.setObjectName("title")
    sub = QLabel("One tap changes desktop, dock, Mew Files, "
                 "AutoMoto and Mew Media Player together.")
    sub.setWordWrap(True); sub.setObjectName("dim")
    lay.addWidget(title); lay.addWidget(sub)
    status = QLabel()

    def refresh():
        theme = load_theme()
        app.setStyleSheet(stylesheet(theme))
        status.setText(f"In use: {theme['label']}")

    for pack, info in PACKS.items():
        btn = QPushButton(f"{info['label']}\nDesktop • Dock • Files • Media")
        btn.setMinimumHeight(84)
        btn.clicked.connect(lambda _=False, p=pack: (
            subprocess.run(["mewos-theme", p]), refresh()))
        lay.addWidget(btn)
    lay.addWidget(status)
    lay_title = QLabel("Layout — only three, Hybrid is default")
    lay_title.setObjectName("title"); lay.addWidget(lay_title)
    for name, label in LAYOUTS.items():
        b = QPushButton(label); b.setMinimumHeight(56)
        def _apply(_=False, n=name):
            ok, msg = apply_layout(n); status.setText(msg)
        b.clicked.connect(_apply); lay.addWidget(b)
    note = QLabel("Login screen follows on next branding refresh. "
                  "Full settings arrive as their own module.")
    note.setWordWrap(True); note.setObjectName("dim"); lay.addWidget(note)
    refresh(); win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
