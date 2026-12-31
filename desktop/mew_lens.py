#!/usr/bin/env python3
"""Mew Lens by Mewlith — see a picture, find it, read it, measure it.

Compact toolbar: VERY small icons (18px), large text labels, tooltips.
Tools pop up smartly only when needed as floating panels animated by
the central motion system (150-300ms, reduced-motion respected).
Local first: OCR every language, colours, sizes, similar, duplicates.
Web search is a browser handoff with upload confirmation — no plugin,
no API key, nothing uploaded silently. Voice: option only, off.
"""
import os
import subprocess
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, "/opt/mewlith/files")
try:
    import mew_lens_core as lens
    import mew_motion as motion
    import mew_theme as theme
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import mew_lens_core as lens
    import mew_motion as motion
    import mew_theme as theme

try:
    import automoto_core as core
except Exception:
    core = None

ICON_PX = 18          # very small tool icons — Yasin: do not make big
LABEL_PT = 13         # large text labels stay readable


def log(action, detail=""):
    if core:
        try:
            core.log_activity(f"Mew Lens: {action}", detail)
        except Exception:
            pass


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        from PySide6.QtCore import Qt, QSize, QPoint
        from PySide6.QtGui import (QAction, QColor, QGuiApplication,
                                   QImage, QPainter, QPen, QPixmap)
        from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox,
                                       QFileDialog, QFrame, QHBoxLayout,
                                       QInputDialog, QLabel, QLineEdit,
                                       QListWidget, QMainWindow,
                                       QMessageBox, QPushButton,
                                       QScrollArea, QSlider, QSplitter,
                                       QTextEdit, QToolBar, QVBoxLayout,
                                       QWidget)
    except ImportError:
        print("Mew Lens needs PySide6 — run bash vm-desktop.sh")
        return 1

    app = QApplication(sys.argv)
    app.setApplicationName("Mew Lens")
    app.setDesktopFileName("mew-lens")
    pal = theme.load_theme()
    app.setStyleSheet(theme.stylesheet(pal) if hasattr(theme, "stylesheet")
                      else "")

    win = QMainWindow()
    win.setWindowTitle("Mew Lens by Mewlith")
    win.resize(1180, 760)
    state = {"path": None, "zoom": 1.0, "angle": 0, "grid": False,
             "ruler": False, "tool": "view", "annotation": lens.Annotation(),
             "px_per_cm": None, "ocr": None, "measure_from": None}

    # --- canvas -----------------------------------------------------------
    class Canvas(QLabel):
        def __init__(self):
            super().__init__("Drop a picture here, paste one, or tap Open")
            self.setAlignment(Qt.AlignCenter)
            self.setAcceptDrops(True)
            self.setMinimumSize(520, 420)
            self._drag = None

        def dragEnterEvent(self, e):
            if e.mimeData().hasUrls() or e.mimeData().hasImage():
                e.acceptProposedAction()

        def dropEvent(self, e):
            if e.mimeData().hasUrls():
                load(e.mimeData().urls()[0].toLocalFile())
            elif e.mimeData().hasImage():
                tmp = Path.home() / ".cache" / "mewos" / "lens-drop.png"
                tmp.parent.mkdir(parents=True, exist_ok=True)
                e.mimeData().imageData().save(str(tmp))
                load(str(tmp))

        def paintEvent(self, e):
            super().paintEvent(e)
            painter = QPainter(self)
            if state["grid"]:
                painter.setPen(QPen(QColor(139, 92, 246, 90), 1))
                for x in range(0, self.width(), 40):
                    painter.drawLine(x, 0, x, self.height())
                for y in range(0, self.height(), 40):
                    painter.drawLine(0, y, self.width(), y)
            if state["ruler"]:
                painter.setPen(QPen(QColor(196, 181, 253), 1))
                for x in range(0, self.width(), 10):
                    painter.drawLine(x, 0, x, 14 if x % 50 == 0 else 8)
                    if x % 100 == 0:
                        painter.drawText(x + 2, 28, str(x))

        def mousePressEvent(self, e):
            self._drag = e.position().toPoint()
            if state["tool"] == "measure":
                if state["measure_from"] is None:
                    state["measure_from"] = self._drag
                    status("Measure: tap the second point")
                else:
                    a, b = state["measure_from"], self._drag
                    px = ((a.x() - b.x()) ** 2 + (a.y() - b.y()) ** 2) ** .5
                    m = lens.measure(px / state["zoom"],
                                     state["px_per_cm"])
                    show_result("Size of thing",
                                f"{m['px']} px"
                                + (f" = {m['cm']} cm ({m['inch']} inch)"
                                   if m["cm"] else f"\n{m['note']}"))
                    state["measure_from"] = None
            elif state["tool"] == "colour" and state["path"]:
                scale = image_scale()
                codes = lens.pixel_colour(
                    state["path"], self._drag.x() / scale,
                    self._drag.y() / scale)
                QGuiApplication.clipboard().setText(codes["hex"])
                show_result("Colour copied",
                            f"{codes['hex']}  {codes['rgb_text']}  "
                            f"{codes['hsl_text']}")

        def mouseReleaseEvent(self, e):
            end = e.position().toPoint()
            if self._drag is None or not state["path"]:
                return
            scale = image_scale()
            a = (self._drag.x() / scale, self._drag.y() / scale)
            b = (end.x() / scale, end.y() / scale)
            tool = state["tool"]
            if tool in ("draw", "brush", "eraser"):
                state["annotation"].add_stroke(
                    [a, b], width=10 if tool == "brush" else 4,
                    eraser=tool == "eraser")
                status("Drawn on the copy — Save copy keeps original safe")
            elif tool in ("rectangle", "ellipse", "line"):
                state["annotation"].add_shape(
                    tool, (a[0], a[1], b[0], b[1]))
                box = lens.bbox_size((a[0], a[1], b[0], b[1]),
                                     state["px_per_cm"])
                status(f"Shape {box['width_px']:.0f} x "
                       f"{box['height_px']:.0f} px")
            elif tool == "crop":
                out = Path.home() / ".cache" / "mewos" / "lens-crop.png"
                out.parent.mkdir(parents=True, exist_ok=True)
                lens.crop_rotate(state["path"], out,
                                 box=(min(a[0], b[0]), min(a[1], b[1]),
                                      max(a[0], b[0]), max(a[1], b[1])))
                load(str(out))
                status("Cropped copy loaded — original untouched")
            self._drag = None

    canvas = Canvas()
    result = QTextEdit(readOnly=True)
    result.setMinimumWidth(340)
    palette_row = QHBoxLayout()
    status_label = QLabel("Local first. Nothing uploads without you.")

    def status(text):
        status_label.setText(text)

    def show_result(title, text):
        result.setPlainText(f"{title}\n\n{text}")
        log(title, text[:120])

    def image_scale():
        if not state["path"]:
            return 1.0
        facts = lens.image_facts(state["path"])
        return max(0.01, canvas.width() / max(1, facts["width"]))

    def refresh_canvas():
        if not state["path"]:
            return
        pix = QPixmap(state["path"])
        if state["angle"]:
            pix = pix.transformed(
                __import__("PySide6.QtGui", fromlist=["QTransform"])
                .QTransform().rotate(state["angle"]))
        target = QSize(int(canvas.width() * state["zoom"]),
                       int(canvas.height() * state["zoom"]))
        canvas.setPixmap(pix.scaled(target, Qt.KeepAspectRatio,
                                    Qt.SmoothTransformation))

    def load(path):
        if not path or not Path(path).exists():
            return
        state.update(path=path, zoom=1.0, angle=0,
                     annotation=lens.Annotation())
        refresh_canvas()
        facts = lens.image_facts(path)
        text = (f"{facts['name']}\n{facts['width']} x {facts['height']} px"
                f"  •  {facts['megapixels']} MP  •  {facts['file_size']}"
                f"  •  {facts['format']}")
        if facts["location_warning"]:
            text += f"\n\n⚠ {facts['location_warning']}"
        show_result("Picture", text)
        show_palette()
        log("opened picture", facts["name"])

    def show_palette():
        while palette_row.count():
            item = palette_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if not state["path"]:
            return
        try:
            colours = lens.smart_palette(state["path"], 8)
        except Exception:
            return
        for c in colours:
            btn = QPushButton()
            btn.setFixedSize(34, 34)
            btn.setStyleSheet(f"background:{c['hex']};border-radius:8px;")
            btn.setToolTip(f"{c['hex']} {c['rgb_text']} {c['hsl_text']} "
                           f"{c['share']}% — tap copies HEX")
            btn.clicked.connect(
                lambda _=False, hexv=c["hex"]: (
                    QGuiApplication.clipboard().setText(hexv),
                    status(f"Copied {hexv}")))
            palette_row.addWidget(btn)
        palette_row.addStretch()

    # --- floating tool popups (smart: only when needed) -------------------
    popups = {}

    def popup(name, build):
        if name in popups:
            panel = popups[name]
            motion.animate_popup(panel, show=not panel.isVisible())
            return panel
        panel = QFrame(win)
        panel.setFrameShape(QFrame.StyledPanel)
        panel.setStyleSheet(
            f"background:{pal['surface']};border:1px solid "
            f"{pal['border']};border-radius:14px;")
        layout = QVBoxLayout(panel)
        build(layout)
        panel.adjustSize()
        panel.move(70, 64)
        popups[name] = panel
        motion.animate_popup(panel, show=True)
        return panel

    def need_image():
        if state["path"]:
            return True
        status("Open a picture first")
        return False

    # --- actions ------------------------------------------------------------
    def do_open():
        path, _ = QFileDialog.getOpenFileName(
            win, "Open picture", str(Path.home() / "Pictures"),
            "Images (*.png *.jpg *.jpeg *.webp *.gif *.bmp *.tif *.tiff)")
        load(path)

    def do_paste():
        image = QGuiApplication.clipboard().image()
        if image.isNull():
            status("Clipboard has no picture — copy one first")
            return
        tmp = Path.home() / ".cache" / "mewos" / "lens-paste.png"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        image.save(str(tmp))
        load(str(tmp))

    def do_screenshot():
        for cmd in (["spectacle", "-b", "-n", "-o"], ["gnome-screenshot",
                    "-f"], ["scrot"]):
            exe = __import__("shutil").which(cmd[0])
            if exe:
                tmp = Path.home() / ".cache" / "mewos" / "lens-shot.png"
                tmp.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(cmd + [str(tmp)], timeout=30)
                load(str(tmp))
                return
        status("No screenshot tool found on this system — honest, "
               "nothing faked")

    def do_ocr():
        if not need_image():
            return
        status("Reading every language…")
        app.processEvents()
        chosen = lang_combo.currentData()
        res = lens.ocr(state["path"], chosen or "auto")
        state["ocr"] = res
        if not res["ok"]:
            show_result("Read text", res["error"])
            return
        head = (f"Languages: {', '.join(res['lang_names'])}  •  "
                f"confidence {res['mean_conf']}%  •  "
                f"{res['unsure']} unsure word(s) marked [?word]"
                + ("  •  right-to-left" if res["rtl"] else ""))
        body = res["marked"] or "No text found in this picture."
        if res["transliteration"] != res["text"]:
            body += ("\n\nTransliteration (approximate):\n"
                     + res["transliteration"])
        show_result("Text in picture", head + "\n\n" + body)
        status("Unsure words are marked — never presented as fact")

    def do_search_text():
        if state["ocr"] and state["ocr"]["text"]:
            webbrowser.open("https://www.google.com/search?q=" +
                            __import__("urllib.parse", fromlist=["quote"])
                            .quote(state["ocr"]["text"][:200]))
            log("searched OCR text in default browser")
        else:
            status("Read the text first")

    def do_copy_text():
        if state["ocr"] and state["ocr"]["text"]:
            QGuiApplication.clipboard().setText(state["ocr"]["text"])
            status("Text copied exactly as read")
        else:
            status("Read the text first")

    def do_similar():
        if not need_image():
            return
        folders = [Path.home() / d for d in
                   ("Pictures", "Downloads", "Documents", "Desktop")]
        found = lens.similar_images(state["path"], folders)
        show_result("Similar in your library",
                    "\n".join(f"{f['path']}  (difference {f['distance']})"
                              for f in found)
                    or "No similar pictures found in your folders.")

    def do_duplicates():
        folders = [Path.home() / d for d in
                   ("Pictures", "Downloads", "Documents", "Desktop")]
        groups = lens.duplicates(folders)
        show_result("Duplicates",
                    "\n\n".join("\n".join(g) for g in groups)
                    or "No exact duplicates found. Nothing deleted.")

    def do_facts():
        if not need_image():
            return
        facts = lens.image_facts(state["path"])
        lines = [f"Size: {facts['width']} x {facts['height']} px",
                 f"File: {facts['file_size']} ({facts['file_bytes']} bytes)",
                 f"Format: {facts['format']}  •  {facts['megapixels']} MP"]
        if facts["location_warning"]:
            lines.append("⚠ " + facts["location_warning"])
        lines += [f"{k}: {v}" for k, v in facts["exif"].items()]
        show_result("Photo facts", "\n".join(lines))

    def do_barcode():
        if not need_image():
            return
        res = lens.read_barcode_qr(state["path"])
        show_result("Barcode / QR",
                    "\n".join(f"{c['type']}: {c['data']}"
                              for c in res["codes"])
                    or res.get("error", "No code found."))

    def do_web(engine):
        if not need_image():
            return
        answer = QMessageBox.question(
            win, "Search this picture?",
            f"This opens {engine} in your default browser. The picture "
            "only uploads if YOU confirm it there. Mew Lens uploads "
            "nothing itself.")
        if answer == QMessageBox.Yes:
            webbrowser.open(lens.UPLOAD_PAGES[engine])
            log(f"opened {engine} upload page (user confirms)")

    def do_url_search():
        url, ok = QInputDialog.getText(
            win, "Search web image", "Paste the picture's web address:")
        if ok and url.startswith("http"):
            def build(layout):
                layout.addWidget(QLabel("Search this web picture with:"))
                for engine, link in lens.web_search_urls(url).items():
                    btn = QPushButton(engine)
                    btn.clicked.connect(
                        lambda _=False, u=link: webbrowser.open(u))
                    layout.addWidget(btn)
            popup("url", build)

    def do_save_copy():
        if not need_image():
            return
        src = Path(state["path"])
        out = src.with_name(src.stem + "-mewlens.png")
        state["annotation"].render(state["path"], out)
        show_result("Saved copy", f"{out}\nOriginal untouched.")
        log("saved annotated copy", str(out))

    def set_tool(tool, label):
        state["tool"] = tool
        status(f"Tool: {label}")

    def annotate_popup():
        def build(layout):
            layout.addWidget(QLabel("Annotate — saved as a copy, "
                                    "original untouched"))
            row = QHBoxLayout()
            for tool, label, tip in [
                    ("draw", "✎", "Scratch / draw"),
                    ("brush", "🖌", "Paint brush"),
                    ("rectangle", "▭", "Rectangle shape"),
                    ("ellipse", "◯", "Circle shape"),
                    ("line", "╱", "Line shape"),
                    ("eraser", "⌫", "Eraser")]:
                btn = QPushButton(label)
                btn.setFixedSize(30, 30)
                btn.setToolTip(tip)
                btn.clicked.connect(
                    lambda _=False, t=tool, l=tip: set_tool(t, l))
                row.addWidget(btn)
            layout.addLayout(row)
            text_btn = QPushButton("Add text…")
            text_btn.clicked.connect(add_text)
            layout.addWidget(text_btn)
            undo_btn = QPushButton("Undo")
            undo_btn.clicked.connect(
                lambda: (state["annotation"].undo(),
                         status("Undone")))
            layout.addWidget(undo_btn)
            save_btn = QPushButton("Save copy")
            save_btn.clicked.connect(do_save_copy)
            layout.addWidget(save_btn)
        popup("annotate", build)

    def add_text():
        text, ok = QInputDialog.getText(win, "Add text", "Text:")
        if ok and text:
            state["annotation"].add_text((40, 40), text)
            status("Text added to the copy — Save copy to keep it")

    def measure_popup():
        def build(layout):
            layout.addWidget(QLabel("Measure — tap two points on the "
                                    "picture"))
            layout.addWidget(QLabel("Calibrate: pixels per cm"))
            slider = QSlider(Qt.Horizontal)
            slider.setRange(5, 200)
            slider.setValue(38)
            value = QLabel("38 px/cm (≈96 DPI screen)")
            slider.valueChanged.connect(
                lambda v: (state.__setitem__("px_per_cm", float(v)),
                           value.setText(f"{v} px/cm")))
            state["px_per_cm"] = 38.0
            layout.addWidget(slider)
            layout.addWidget(value)
            btn = QPushButton("Start measuring")
            btn.clicked.connect(lambda: set_tool("measure", "Measure"))
            layout.addWidget(btn)
        popup("measure", build)

    # --- compact toolbar: very small icons, large labels, tooltips --------
    toolbar = QToolBar("Mew Lens tools")
    toolbar.setIconSize(QSize(ICON_PX, ICON_PX))
    toolbar.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    win.addToolBar(toolbar)
    tools = [
        ("📂", "Open", "Open a picture", do_open),
        ("📋", "Paste", "Paste picture from clipboard", do_paste),
        ("📸", "Shot", "Screenshot", do_screenshot),
        ("🔤", "Read", "Read text — every language", do_ocr),
        ("🔎", "Search text", "Search the read text in your browser",
         do_search_text),
        ("⧉", "Copy text", "Copy read text", do_copy_text),
        ("🖼", "Similar", "Similar pictures in your library", do_similar),
        ("👯", "Duplicates", "Exact duplicates (never deletes)",
         do_duplicates),
        ("ℹ", "Facts", "Photo facts + location warning", do_facts),
        ("🎨", "Colour", "Tap picture to copy colour code",
         lambda: set_tool("colour", "Copy colour")),
        ("📐", "Measure", "Size of thing — measure tool", measure_popup),
        ("✂", "Crop", "Drag on picture to crop a copy",
         lambda: set_tool("crop", "Crop")),
        ("⟳", "Rotate", "Rotate view 90°",
         lambda: (state.__setitem__("angle",
                                    (state["angle"] + 90) % 360),
                  refresh_canvas())),
        ("＋", "Zoom", "Zoom in",
         lambda: (state.__setitem__("zoom", state["zoom"] * 1.25),
                  refresh_canvas())),
        ("－", "Zoom out", "Zoom out",
         lambda: (state.__setitem__("zoom", state["zoom"] / 1.25),
                  refresh_canvas())),
        ("▦", "Grid", "Toggle grid",
         lambda: (state.__setitem__("grid", not state["grid"]),
                  canvas.update())),
        ("📏", "Ruler", "Toggle ruler",
         lambda: (state.__setitem__("ruler", not state["ruler"]),
                  canvas.update())),
        ("✎", "Annotate", "Text, draw, brush, shapes, eraser",
         annotate_popup),
        ("▦", "QR", "Barcode / QR", do_barcode),
        ("🌐", "Lens web", "Google Lens in your browser (you confirm)",
         lambda: do_web("Google Lens")),
        ("🔗", "URL", "Search a web picture by its address",
         do_url_search),
    ]
    for icon, label, tip, fn in tools:
        action = QAction(f"{icon} {label}", win)
        action.setToolTip(tip)
        action.triggered.connect(fn)
        toolbar.addAction(action)

    # language picker + voice option (off by default) + translate note
    lang_combo = QComboBox()
    lang_combo.addItem("Auto — every language", "auto")
    have = set(lens.installed_languages())
    for code in lens.REQUIRED + sorted(set(lens.LANGUAGES) - set(lens.REQUIRED)):
        mark = "" if code in have else " (pack installs with vm-desktop)"
        lang_combo.addItem(f"{lens.LANGUAGES[code]}{mark}", code)
    lang_combo.setToolTip("OCR language — auto tries every script family")
    voice = QCheckBox("Voice (option only)")
    voice.setChecked(False)
    voice.setToolTip("Voice is only an option inside Mew Lens — "
                     "typing/tapping always works")
    translate_btn = QPushButton("Translate")
    translate_btn.setToolTip("Translate read text (optional LLM module)")
    translate_btn.clicked.connect(
        lambda: show_result("Translate", lens.translate_note(
            state["ocr"]["text"] if state["ocr"] else "")))

    top = QHBoxLayout()
    top.addWidget(QLabel("Language:"))
    top.addWidget(lang_combo, 1)
    top.addWidget(translate_btn)
    top.addWidget(voice)

    right = QVBoxLayout()
    right.addWidget(QLabel("Smart colours — tap copies HEX"))
    right.addLayout(palette_row)
    right.addWidget(result, 1)
    right.addWidget(status_label)
    right_widget = QWidget()
    right_widget.setLayout(right)

    splitter = QSplitter()
    splitter.addWidget(canvas)
    splitter.addWidget(right_widget)
    splitter.setSizes([720, 420])
    central = QWidget()
    layout = QVBoxLayout(central)
    layout.addLayout(top)
    layout.addWidget(splitter, 1)
    win.setCentralWidget(central)

    if argv and Path(argv[0]).exists():
        load(argv[0])
    win.show()
    log("opened Mew Lens")
    shot = os.environ.get("MEW_LENS_SCREENSHOT")
    if shot:  # headless proof screenshot, then quit
        from PySide6.QtCore import QTimer
        def _grab():
            do_ocr()
            app.processEvents()
            win.grab().save(shot)
            app.quit()
        QTimer.singleShot(600, _grab)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
