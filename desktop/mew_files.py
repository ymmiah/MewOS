#!/usr/bin/env python3
"""Mew Files by Mewlith — our own file manager.

Midnight Line / Violet Glass / Mono Paw from central theme, live:
change the pack in Mew Settings and this window restyles itself.
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/opt/mewlith/files")
try:
    from mew_theme import load_theme, show_error_window, stylesheet, watch_paths
except ImportError:  # installed layout fallback
    def load_theme():
        return {"label": "Midnight Line", "accent": "#8B5CF6"}
    def stylesheet(theme=None):
        return "QWidget{background:#0D1117;color:#F3F4F6;font-size:17px;}"
    def watch_paths():
        return []
    def show_error_window(title, message):
        print(f"{title}: {message}")
        return False


# ---------- file operations (tested logic, no GUI needed) ----------
def list_entries(folder, show_hidden=False, query=""):
    folder = Path(folder)
    out = []
    for p in folder.iterdir():
        if not show_hidden and p.name.startswith("."):
            continue
        if query and query.lower() not in p.name.lower():
            continue
        try:
            st = p.stat()
            size, mtime = st.st_size, st.st_mtime
        except OSError:
            size, mtime = 0, 0
        out.append({"path": p, "name": p.name, "is_dir": p.is_dir(),
                    "size": size, "mtime": mtime})
    out.sort(key=lambda e: (not e["is_dir"], e["name"].lower()))
    return out


def human_size(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def new_folder(parent, name):
    target = Path(parent) / name.strip()
    if not name.strip() or "/" in name:
        raise ValueError("Folder name cannot be empty or contain /")
    target.mkdir()
    return target


def rename(path, new_name):
    path = Path(path)
    if not new_name.strip() or "/" in new_name:
        raise ValueError("Name cannot be empty or contain /")
    target = path.with_name(new_name.strip())
    if target.exists():
        raise FileExistsError(f"{new_name} already exists")
    path.rename(target)
    return target


def trash_dir():
    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    d = base / "Trash" / "files"
    d.mkdir(parents=True, exist_ok=True)
    (base / "Trash" / "info").mkdir(parents=True, exist_ok=True)
    return d


def move_to_trash(path):
    path = Path(path)
    dest = trash_dir() / path.name
    n = 1
    while dest.exists():
        dest = trash_dir() / f"{path.stem} ({n}){path.suffix}"
        n += 1
    info = trash_dir().parent / "info" / (dest.name + ".trashinfo")
    info.write_text("[Trash Info]\nPath=%s\nDeletionDate=%s\n" % (
        path.resolve(), time.strftime("%Y-%m-%dT%H:%M:%S")))
    shutil.move(str(path), str(dest))
    return dest


def properties(path):
    p = Path(path)
    st = p.stat()
    return {"Name": p.name, "Where": str(p.parent),
            "Type": "Folder" if p.is_dir() else (p.suffix or "File"),
            "Size": human_size(st.st_size) if not p.is_dir() else
                    f"{sum(1 for _ in p.rglob('*'))} items",
            "Changed": time.strftime("%d %b %Y %H:%M", time.localtime(st.st_mtime))}


def places():
    home = Path.home()
    return [("Home", home), ("Desktop", home / "Desktop"),
            ("Documents", home / "Documents"), ("Downloads", home / "Downloads"),
            ("Pictures", home / "Pictures"), ("Music", home / "Music"),
            ("Videos", home / "Videos"), ("Trash", trash_dir())]


# ---------- GUI ----------
def main(argv):
    try:
        from PySide6.QtCore import QFileSystemWatcher, Qt, QTimer
        from PySide6.QtGui import QAction, QIcon, QKeySequence, QShortcut
        from PySide6.QtWidgets import (QApplication, QHBoxLayout, QInputDialog,
                                       QLabel, QLineEdit, QListWidget,
                                       QListWidgetItem, QMainWindow, QMenu,
                                       QMessageBox, QPushButton, QSplitter,
                                       QTreeWidget, QTreeWidgetItem, QVBoxLayout,
                                       QWidget)
    except ImportError:
        show_error_window(
            "Mew Files by Mewlith",
            "Mew Files needs PySide6. Install: "
            "sudo apt install python3-pyside6.qtwidgets\n"
            "Then click Mew Files again. Nothing is faked.")
        return 1

    app = QApplication(argv); app.setApplicationName("mew-files"); app.setDesktopFileName("mew-files")
    start = Path(argv[1]).expanduser() if len(argv) > 1 else Path.home()
    if str(start) == "trash:":
        start = trash_dir()

    win = QMainWindow()
    win.setWindowTitle("Mew Files by Mewlith")
    win.resize(1080, 680)
    state = {"folder": start if start.is_dir() else Path.home(),
             "grid": True, "history": []}

    def apply_theme():
        theme = load_theme()
        app.setStyleSheet(stylesheet(theme))
        win.setWindowTitle(f"Mew Files by Mewlith — {theme['label']}")
    apply_theme()
    watcher = QFileSystemWatcher(watch_paths())
    watcher.fileChanged.connect(lambda *_: (apply_theme(), QTimer.singleShot(
        300, lambda: watcher.addPaths(watch_paths()))))
    watcher.directoryChanged.connect(lambda *_: apply_theme())

    central = QWidget(); win.setCentralWidget(central)
    root = QVBoxLayout(central)
    bar = QHBoxLayout()
    back = QPushButton("← Back"); up = QPushButton("↑ Up")
    crumbs = QLabel(); crumbs.setObjectName("dim")
    search = QLineEdit(); search.setPlaceholderText("Search this folder…")
    toggle = QPushButton("List view"); newbtn = QPushButton("+ New folder")
    newbtn.setObjectName("primary")
    for w in (back, up, crumbs, search, toggle, newbtn):
        bar.addWidget(w)
    root.addLayout(bar)

    split = QSplitter()
    side = QListWidget(); side.setMaximumWidth(260)
    for label, path in places():
        item = QListWidgetItem(label); item.setData(Qt.UserRole, str(path))
        side.addItem(item)
    grid = QListWidget()
    grid.setViewMode(QListWidget.IconMode)
    from PySide6.QtCore import QSize
    grid.setIconSize(QSize(56, 56))
    def mew_icon(name):
        icon = QIcon.fromTheme(name)
        if not icon.isNull():
            return icon
        for base in (Path.home() / ".local/share/icons/hicolor/scalable/apps",
                     Path("/usr/share/icons/hicolor/scalable/apps"),
                     Path(__file__).parent / "icons"):
            f = base / f"{name}.svg"
            if f.exists():
                return QIcon(str(f))
        return QIcon()
    folder_icon, file_icon = mew_icon("mew-folder"), mew_icon("mew-file")
    grid.setResizeMode(QListWidget.Adjust)
    grid.setContextMenuPolicy(Qt.CustomContextMenu)
    table = QTreeWidget()
    table.setIconSize(QSize(28, 28))
    table.setHeaderLabels(["Name", "Size", "Changed"])
    table.setContextMenuPolicy(Qt.CustomContextMenu)
    table.hide()
    split.addWidget(side); split.addWidget(grid); split.addWidget(table)
    split.setStretchFactor(1, 1); split.setStretchFactor(2, 1)
    root.addWidget(split)
    status = QLabel(); status.setObjectName("dim"); root.addWidget(status)

    def current_path():
        view = grid if state["grid"] else table
        item = view.currentItem()
        return Path(item.data(0, Qt.UserRole) if not state["grid"]
                    else item.data(Qt.UserRole)) if item else None

    def refresh():
        folder = state["folder"]
        crumbs.setText("  ›  ".join(["Home"] + [
            p for p in folder.relative_to(Path.home()).parts])
            if str(folder).startswith(str(Path.home())) else str(folder))
        try:
            entries = list_entries(folder, query=search.text())
        except OSError as e:
            QMessageBox.warning(win, "Mew Files", f"Cannot open folder: {e}")
            return
        grid.clear(); table.clear()
        for e in entries:
            icon = folder_icon if e["is_dir"] else file_icon
            item = QListWidgetItem(icon, e['name'])
            item.setData(Qt.UserRole, str(e["path"]))
            grid.addItem(item)
            row = QTreeWidgetItem([e["name"],
                                   "—" if e["is_dir"] else human_size(e["size"]),
                                   time.strftime("%d %b %Y",
                                                 time.localtime(e["mtime"]))])
            row.setIcon(0, icon)
            row.setData(0, Qt.UserRole, str(e["path"]))
            table.addTopLevelItem(row)
        status.setText(f"{len(entries)} items  •  {folder}")

    def go(folder, remember=True):
        folder = Path(folder)
        if not folder.is_dir():
            open_file(folder); return
        if remember:
            state["history"].append(state["folder"])
        state["folder"] = folder; search.clear(); refresh()

    def open_file(path):
        subprocess.Popen(["xdg-open", str(path)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def open_current():
        p = current_path()
        if p:
            go(p) if p.is_dir() else open_file(p)

    def ask_new_folder():
        name, ok = QInputDialog.getText(win, "New folder", "Folder name:")
        if ok and name.strip():
            try:
                new_folder(state["folder"], name); refresh()
            except Exception as e:
                QMessageBox.warning(win, "Mew Files", str(e))

    def ask_rename():
        p = current_path()
        if not p:
            return
        name, ok = QInputDialog.getText(win, "Rename", "New name:", text=p.name)
        if ok and name.strip() and name != p.name:
            try:
                rename(p, name); refresh()
            except Exception as e:
                QMessageBox.warning(win, "Mew Files", str(e))

    def ask_trash():
        p = current_path()
        if p and QMessageBox.question(
                win, "Move to Trash", f"Move {p.name} to Trash?") == QMessageBox.Yes:
            move_to_trash(p); refresh()

    def show_props():
        p = current_path()
        if p:
            QMessageBox.information(win, "Properties", "\n".join(
                f"{k}: {v}" for k, v in properties(p).items()))

    def context_menu(pos):
        menu = QMenu(win)
        for label, fn in [("Open", open_current), ("Rename", ask_rename),
                          ("Move to Trash", ask_trash),
                          ("Properties", show_props), ("New folder", ask_new_folder),
                          ("Refresh", refresh)]:
            act = QAction(label, win); act.triggered.connect(fn)
            menu.addAction(act)
        view = grid if state["grid"] else table
        menu.exec(view.viewport().mapToGlobal(pos))

    side.itemClicked.connect(lambda i: go(i.data(Qt.UserRole)))
    grid.itemDoubleClicked.connect(lambda *_: open_current())
    table.itemDoubleClicked.connect(lambda *_: open_current())
    grid.customContextMenuRequested.connect(context_menu)
    table.customContextMenuRequested.connect(context_menu)
    search.textChanged.connect(lambda *_: refresh())
    newbtn.clicked.connect(ask_new_folder)
    up.clicked.connect(lambda: go(state["folder"].parent))
    back.clicked.connect(lambda: state["history"] and
                         go(state["history"].pop(), remember=False))

    def flip():
        state["grid"] = not state["grid"]
        grid.setVisible(state["grid"]); table.setVisible(not state["grid"])
        toggle.setText("List view" if state["grid"] else "Grid view")
        refresh()
    toggle.clicked.connect(flip)
    for keys, fn in [("Ctrl+N", ask_new_folder), ("F2", ask_rename),
                     ("Delete", ask_trash), ("Return", open_current),
                     ("Alt+Left", lambda: state["history"] and
                      go(state["history"].pop(), remember=False)),
                     ("Alt+Up", lambda: go(state["folder"].parent)),
                     ("Ctrl+F", search.setFocus), ("Ctrl+R", refresh)]:
        QShortcut(QKeySequence(keys), win).activated.connect(fn)

    refresh()
    screen = app.primaryScreen()
    if screen:
        geo = screen.availableGeometry()
        win.move(geo.center().x() - win.width() // 2,
                 geo.center().y() - win.height() // 2)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
