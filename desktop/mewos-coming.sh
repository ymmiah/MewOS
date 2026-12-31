#!/usr/bin/env bash
# Honest visible placeholder — never silent.
NAME="${1:-This Mewlith app}"
[ "$NAME" = "--check" ] && { echo "mewos-coming ok"; exit 0; }
MSG="$NAME is coming as its own Mewlith module. It will install and update alone from the signed registry. Nothing is faked."
echo "$MSG" >> "${XDG_CACHE_HOME:-$HOME/.cache}/mewos-launch.log" 2>/dev/null || true
if command -v kdialog >/dev/null; then exec kdialog --title "MewOS by Mewlith" --msgbox "$MSG"; fi
if command -v zenity >/dev/null; then exec zenity --info --title="MewOS by Mewlith" --text="$MSG" --width=520; fi
exec python3 - "$MSG" <<'PY'
import sys
try:
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication(sys.argv[:1])
    box = QMessageBox(); box.setWindowTitle("MewOS by Mewlith")
    box.setText(sys.argv[1]); box.setStyleSheet("background:#0D1117;color:#F3F4F6;font-size:18px;")
    box.exec()
except Exception:
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk(); root.withdraw()
        messagebox.showinfo("MewOS by Mewlith", sys.argv[1])
    except Exception as e:
        print(sys.argv[1], e); raise SystemExit(1)
PY
