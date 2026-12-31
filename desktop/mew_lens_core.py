#!/usr/bin/env python3
"""Mew Lens core — pure, testable, no GUI.

Local vision first, private and offline: OCR in every language
Tesseract ships, similar images in your own library, duplicates,
photo facts, smart colours, sizes and measure, annotate on a copy.
Web search is a browser handoff only: a public image URL goes one
click to Google Lens / Bing / TinEye / Yandex; a local picture is
never uploaded silently — the user confirms in their own browser.
No plugin, no API key, nothing scraped.

OCR honesty rule (Yasin): every word carries a confidence score.
Words under 60% are marked [?unsure] and never presented as fact.
Original script is always preserved; transliteration is an extra,
labelled approximate. Arabic/Urdu/Pashto/Persian are RTL.
"""
import colorsys
import csv
import hashlib
import io
import os
import shutil
import subprocess
import unicodedata
from pathlib import Path
from urllib.parse import quote

# Every language Tesseract ships (tesseract-ocr-all). code -> name.
LANGUAGES = {
    "afr": "Afrikaans", "amh": "Amharic", "ara": "Arabic",
    "asm": "Assamese", "aze": "Azerbaijani", "aze_cyrl": "Azerbaijani (Cyrillic)",
    "bel": "Belarusian", "ben": "Bangla", "bod": "Tibetan",
    "bos": "Bosnian", "bre": "Breton", "bul": "Bulgarian",
    "cat": "Catalan", "ceb": "Cebuano", "ces": "Czech",
    "chi_sim": "Chinese (Simplified)", "chi_tra": "Chinese (Traditional)",
    "chr": "Cherokee", "cos": "Corsican", "cym": "Welsh",
    "dan": "Danish", "deu": "German", "div": "Dhivehi",
    "dzo": "Dzongkha", "ell": "Greek", "eng": "English",
    "enm": "English (Middle)", "epo": "Esperanto", "est": "Estonian",
    "eus": "Basque", "fao": "Faroese", "fas": "Persian / Dari",
    "fil": "Filipino", "fin": "Finnish", "fra": "French",
    "frk": "Frankish", "frm": "French (Middle)", "fry": "Frisian",
    "gla": "Scottish Gaelic", "gle": "Irish", "glg": "Galician",
    "grc": "Greek (Ancient)", "guj": "Gujarati", "hat": "Haitian",
    "heb": "Hebrew", "hin": "Hindi", "hrv": "Croatian",
    "hun": "Hungarian", "hye": "Armenian", "iku": "Inuktitut",
    "ind": "Indonesian", "isl": "Icelandic", "ita": "Italian",
    "ita_old": "Italian (Old)", "jav": "Javanese", "jpn": "Japanese",
    "kan": "Kannada", "kat": "Georgian", "kat_old": "Georgian (Old)",
    "kaz": "Kazakh", "khm": "Khmer", "kir": "Kyrgyz",
    "kmr": "Kurdish (Latin)", "kor": "Korean", "lao": "Lao",
    "lat": "Latin", "lav": "Latvian", "lit": "Lithuanian",
    "ltz": "Luxembourgish", "mal": "Malayalam", "mar": "Marathi",
    "mkd": "Macedonian", "mlt": "Maltese", "mon": "Mongolian",
    "mri": "Maori", "msa": "Malay", "mya": "Burmese",
    "nep": "Nepali", "nld": "Dutch", "nor": "Norwegian",
    "oci": "Occitan", "ori": "Odia", "osd": "Orientation/script detect",
    "pan": "Punjabi", "pol": "Polish", "por": "Portuguese",
    "pus": "Pashto", "que": "Quechua", "ron": "Romanian",
    "rus": "Russian", "san": "Sanskrit", "sin": "Sinhala",
    "slk": "Slovak", "slv": "Slovenian", "snd": "Sindhi",
    "som": "Somali", "spa": "Spanish", "spa_old": "Spanish (Old)",
    "sqi": "Albanian", "srp": "Serbian", "srp_latn": "Serbian (Latin)",
    "sun": "Sundanese", "swa": "Swahili", "swe": "Swedish",
    "syr": "Syriac", "tam": "Tamil", "tat": "Tatar",
    "tel": "Telugu", "tgk": "Tajik", "tha": "Thai",
    "tir": "Tigrinya", "ton": "Tongan", "tur": "Turkish",
    "uig": "Uyghur", "ukr": "Ukrainian", "urd": "Urdu",
    "uzb": "Uzbek", "uzb_cyrl": "Uzbek (Cyrillic)", "vie": "Vietnamese",
    "yid": "Yiddish", "yor": "Yoruba",
}
# Yasin's named languages — always tried first in auto-detect.
REQUIRED = ["ben", "eng", "ara", "hin", "urd", "fra", "spa", "deu",
            "chi_sim", "chi_tra", "ita", "som", "pol", "pus", "fas"]
RTL_LANGS = {"ara", "urd", "pus", "fas", "heb", "yid", "uig", "snd", "div"}
# Auto-detect candidate groups: script families together, Latin first.
AUTO_GROUPS = [
    "eng+fra+spa+deu+ita+pol",
    "ben", "ara+urd+pus+fas", "hin", "chi_sim", "chi_tra",
]
UNSURE_BELOW = 60.0
# Honest fallback: Tesseract ships no Somali model; Somali is written
# in Latin script, so the Latin/English model reads it. Labelled in UI.
LANG_FALLBACK = {"som": "eng"}

# Optional vision modules — config only, NOT downloaded (Yasin's call).
OPTIONAL_MODULES = {
    "clip": {"name": "Word-search my photos (OpenCLIP)", "licence": "MIT",
             "size_mb": 156, "installed": False},
    "objects": {"name": "Object labels (RT-DETR)", "licence": "Apache-2.0",
                "size_mb": 80, "installed": False},
    "llm": {"name": "Translate/chat (Qwen3-1.7B)", "licence": "Apache-2.0",
            "size_mb": 1400, "installed": False},
}


def installed_languages():
    exe = shutil.which("tesseract")
    if not exe:
        return []
    try:
        out = subprocess.run([exe, "--list-langs"], capture_output=True,
                             text=True, timeout=30).stdout
    except Exception:
        return []
    return [ln.strip() for ln in out.splitlines()[1:] if ln.strip()]


def _tesseract_tsv(image, langs):
    exe = shutil.which("tesseract")
    if not exe:
        return None
    proc = subprocess.run(
        [exe, str(image), "stdout", "-l", langs, "--psm", "6",
         "-c", "tessedit_create_tsv=1"],
        capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        return None
    words = []
    for row in csv.DictReader(io.StringIO(proc.stdout), delimiter="\t",
                              quoting=csv.QUOTE_NONE):
        text = (row.get("text") or "").strip()
        try:
            conf = float(row.get("conf", -1))
        except (TypeError, ValueError):
            conf = -1.0
        if text and conf >= 0:
            words.append({"text": text, "conf": conf,
                          "block": row.get("block_num"),
                          "par": row.get("par_num"),
                          "line": row.get("line_num"),
                          "left": int(float(row.get("left") or 0)),
                          "top": int(float(row.get("top") or 0)),
                          "width": int(float(row.get("width") or 0)),
                          "height": int(float(row.get("height") or 0))})
    return words


def _score(words):
    if not words:
        return 0.0
    return (sum(w["conf"] for w in words) / len(words)) * (len(words) ** 0.5)


def mark_unsure(words):
    """Text with low-confidence words marked [?word] — never as fact."""
    lines, current, key = [], [], None
    for w in words:
        k = (w["block"], w["par"], w["line"])
        if key is not None and k != key:
            lines.append(" ".join(current))
            current = []
        key = k
        current.append(w["text"] if w["conf"] >= UNSURE_BELOW
                       else f"[?{w['text']}]")
    if current:
        lines.append(" ".join(current))
    return "\n".join(lines)


def detect_script(text):
    counts = {}
    for ch in text:
        if ch.isalpha():
            try:
                script = unicodedata.name(ch).split()[0]
            except ValueError:
                continue
            counts[script] = counts.get(script, 0) + 1
    return max(counts, key=counts.get) if counts else ""


def is_rtl(text, langs=""):
    if any(code in RTL_LANGS for code in langs.split("+")):
        return True
    return detect_script(text) in ("ARABIC", "HEBREW", "THAANA")


# Small approximate transliteration (labelled approximate in the UI).
_TRANSLIT = {}
for src, dst in [("অআইঈউঊঋএঐওঔকখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহ",
                  "aaiiuuRieoouk kh g gh ng ch chh j jh ny t th d dh n t th d dh n p ph b bh m y r l sh sh s h".split()),
                 ("अआइईउऊऋएऐओऔकखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह",
                  "aaiiuuRieoouk kh g gh ng ch chh j jh ny t th d dh n t th d dh n p ph b bh m y r l v sh sh s h".split())]:
    _TRANSLIT.update(dict(zip(src, dst)))
_TRANSLIT.update(dict(zip("ابتثجحخدذرزسشصضطظعغفقكلمنهويةؤئءآأإ",
                          "a b t th j h kh d dh r z s sh s d t z a gh f q k l m n h w y a w y ' a a i".split())))


def transliterate(text):
    return "".join(_TRANSLIT.get(ch, ch) for ch in text)


def ocr(image, langs="auto"):
    """OCR with per-word confidence. Returns dict; never invents text."""
    have = installed_languages()
    if not have:
        return {"ok": False, "words": [], "text": "", "marked": "",
                "langs": "", "mean_conf": 0.0, "unsure": 0,
                "error": "Tesseract is not installed yet — run "
                         "bash vm-desktop.sh (installs every language)."}
    if langs == "auto":
        candidates = []
        for group in AUTO_GROUPS:
            usable = "+".join(c for c in group.split("+") if c in have)
            if usable:
                candidates.append(usable)
        # Every other installed language is still reachable: if the
        # best group is weak, try remaining single languages too.
        # Mixed-script pictures: merge best words per region from every
        # group, so Bangla + Arabic + English + Chinese in ONE image
        # all read, each by its own language model.
        pooled = []
        for group in candidates:
            for w in _tesseract_tsv(image, group) or []:
                pooled.append(dict(w, group=group))
        pooled.sort(key=lambda w: -w["conf"])
        accepted = []
        for w in pooled:
            overlap = False
            for a in accepted:
                ix = max(0, min(w["left"] + w["width"],
                                a["left"] + a["width"])
                         - max(w["left"], a["left"]))
                iy = max(0, min(w["top"] + w["height"],
                                a["top"] + a["height"])
                         - max(w["top"], a["top"]))
                inter = ix * iy
                union = (w["width"] * w["height"]
                         + a["width"] * a["height"] - inter) or 1
                if inter / union > 0.15:
                    overlap = True
                    break
            if not overlap and w["conf"] >= 45:
                accepted.append(w)
        accepted.sort(key=lambda w: (round(w["top"] / 30), w["left"]))
        for i, w in enumerate(accepted):
            w["block"], w["par"] = 1, 1
            w["line"] = round(w["top"] / 30)
        groups_used = sorted({w["group"] for w in accepted})
        best = "+".join(groups_used)
        best_words = accepted
        if _score(best_words) < 40:
            tried = {c for g in candidates for c in g.split("+")}
            for code in have:
                if code in tried or code == "osd":
                    continue
                words = _tesseract_tsv(image, code) or []
                if _score(words) > _score(best_words):
                    best, best_words = code, words
        langs, words = best, best_words
    else:
        usable = "+".join(c if c in have else LANG_FALLBACK.get(c, "")
                          for c in langs.split("+"))
        usable = "+".join(c for c in usable.split("+") if c in have)
        if not usable:
            return {"ok": False, "words": [], "text": "", "marked": "",
                    "langs": langs, "mean_conf": 0.0, "unsure": 0,
                    "error": f"Language pack not installed: {langs}"}
        words = _tesseract_tsv(image, usable) or []
        langs = usable
    text = " ".join(w["text"] for w in words)
    return {"ok": True, "words": words, "text": text,
            "marked": mark_unsure(words), "langs": langs,
            "lang_names": [LANGUAGES.get(c, c) for c in langs.split("+")],
            "mean_conf": round(sum(w["conf"] for w in words) / len(words), 1)
            if words else 0.0,
            "unsure": sum(1 for w in words if w["conf"] < UNSURE_BELOW),
            "rtl": is_rtl(text, langs), "script": detect_script(text),
            "transliteration": transliterate(text)}


# --- image facts, colours, size, measure ---------------------------------

def _pil():
    from PIL import Image
    return Image


def image_facts(path):
    p = Path(path)
    facts = {"path": str(p), "name": p.name,
             "file_bytes": p.stat().st_size if p.exists() else 0,
             "file_size": human_size(p.stat().st_size) if p.exists() else "?",
             "width": 0, "height": 0, "format": "", "exif": {},
             "megapixels": 0, "mode": "",
             "has_location": False,
             "location_warning": ""}
    try:
        with _pil().open(p) as img:
            facts.update(width=img.width, height=img.height,
                         format=img.format or "", mode=img.mode,
                         megapixels=round(img.width * img.height / 1e6, 2))
            try:
                exif = img.getexif()
                facts["exif"] = {str(k): str(v)[:120]
                                 for k, v in list(exif.items())[:20]}
                facts["has_location"] = 34853 in exif or any(
                    "GPS" in str(v) for v in exif.values())
            except Exception:
                pass
    except Exception as exc:
        facts["error"] = f"Could not read image: {exc}"
    if facts["has_location"]:
        facts["location_warning"] = ("This photo carries location data. "
                                     "Think before sharing it.")
    return facts


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024.0


def colour_codes(rgb):
    r, g, b = (max(0, min(255, int(v))) for v in rgb[:3])
    h, lightness, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    return {"rgb": (r, g, b), "hex": f"#{r:02X}{g:02X}{b:02X}",
            "rgb_text": f"rgb({r}, {g}, {b})",
            "hsl": (round(h * 360), round(s * 100), round(lightness * 100)),
            "hsl_text": f"hsl({round(h * 360)}, {round(s * 100)}%, "
                        f"{round(lightness * 100)}%)"}


def smart_palette(path, count=8):
    """Dominant colours with HEX/RGB/HSL + share %. Tap-to-copy in UI."""
    Image = _pil()
    with Image.open(path) as img:
        small = img.convert("RGB")
        small.thumbnail((200, 200))
        quantised = small.quantize(colors=count, method=Image.MEDIANCUT)
        palette = quantised.getpalette()
        counts = sorted(quantised.getcolors(), reverse=True)
        total = sum(c for c, _ in counts) or 1
        out = []
        for n, idx in counts[:count]:
            rgb = tuple(palette[idx * 3:idx * 3 + 3])
            entry = colour_codes(rgb)
            entry["share"] = round(100 * n / total, 1)
            out.append(entry)
        return out


def pixel_colour(path, x, y):
    with _pil().open(path) as img:
        rgb = img.convert("RGB").getpixel(
            (max(0, min(img.width - 1, int(x))),
             max(0, min(img.height - 1, int(y)))))
    return colour_codes(rgb)


def measure(px_distance, px_per_cm=None, dpi=None):
    """Measure tool: pixels always; cm/inch only with calibration."""
    out = {"px": round(float(px_distance), 1), "cm": None, "inch": None,
           "note": "Calibrate with a known size (or screen DPI) for cm."}
    per_cm = px_per_cm or (dpi / 2.54 if dpi else None)
    if per_cm:
        out["cm"] = round(px_distance / per_cm, 2)
        out["inch"] = round(px_distance / per_cm / 2.54, 2)
        out["note"] = f"Calibrated at {per_cm:.1f} px per cm."
    return out


def bbox_size(box, px_per_cm=None, dpi=None):
    x0, y0, x1, y1 = box
    w, h = abs(x1 - x0), abs(y1 - y0)
    return {"width_px": w, "height_px": h,
            "width": measure(w, px_per_cm, dpi),
            "height": measure(h, px_per_cm, dpi)}


# --- similar / duplicates --------------------------------------------------

def perceptual_hash(path, size=8):
    Image = _pil()
    with Image.open(path) as img:
        grey = img.convert("L").resize((size, size))
        pixels = list(grey.getdata())
    avg = sum(pixels) / len(pixels)
    bits = 0
    for px in pixels:
        bits = (bits << 1) | (1 if px >= avg else 0)
    return bits


def hash_distance(a, b):
    return bin(a ^ b).count("1")


IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif",
              ".tiff"}


def library_images(folders):
    out = []
    for folder in folders:
        base = Path(folder).expanduser()
        if base.is_dir():
            out += [p for p in base.rglob("*")
                    if p.suffix.lower() in IMAGE_EXTS and p.is_file()]
    return out


def similar_images(path, folders, max_distance=10, limit=12):
    target = perceptual_hash(path)
    scored = []
    for candidate in library_images(folders):
        if Path(candidate).resolve() == Path(path).resolve():
            continue
        try:
            dist = hash_distance(target, perceptual_hash(candidate))
        except Exception:
            continue
        if dist <= max_distance:
            scored.append((dist, str(candidate)))
    return [{"distance": d, "path": p}
            for d, p in sorted(scored)[:limit]]


def duplicates(folders):
    by_hash = {}
    for p in library_images(folders):
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        by_hash.setdefault(digest, []).append(str(p))
    return [group for group in by_hash.values() if len(group) > 1]


# --- barcode / QR (honest when no decoder) --------------------------------

def read_barcode_qr(path):
    try:
        from pyzbar.pyzbar import decode
        from PIL import Image
        results = decode(Image.open(path))
        return {"ok": True, "codes": [{"type": r.type,
                                       "data": r.data.decode("utf-8",
                                                              "replace")}
                                      for r in results]}
    except ImportError:
        return {"ok": False, "codes": [],
                "error": "Barcode/QR decoder not installed yet "
                         "(optional module). Nothing guessed."}


# --- web search handoff (no API, no scraping, confirm upload) -------------

def web_search_urls(image_url):
    u = quote(image_url, safe="")
    return {
        "Google Lens": f"https://lens.google.com/uploadbyurl?url={u}",
        "Bing Visual": "https://www.bing.com/images/searchbyimage"
                       f"?imgurl={u}&cbir=sbi",
        "TinEye": f"https://tineye.com/search?url={u}",
        "Yandex": "https://yandex.com/images/search?rpt=imageview"
                  f"&url={u}",
    }


UPLOAD_PAGES = {
    "Google Lens": "https://lens.google.com/upload",
    "Bing Visual": "https://www.bing.com/images",
    "TinEye": "https://tineye.com/",
    "Yandex": "https://yandex.com/images/",
}


def translate_note(text):
    return ("Translate needs the optional local LLM module "
            "(not downloaded yet). Original text is kept exactly; "
            "nothing is guessed.")


# --- annotate on a copy (original untouched) -------------------------------

class Annotation:
    """Strokes, shapes, text, eraser marks. Undo stack. Renders to a
    COPY of the image; the original file is never touched."""

    def __init__(self):
        self.items = []

    def add_stroke(self, points, colour="#8B5CF6", width=4, eraser=False):
        self.items.append({"kind": "eraser" if eraser else "stroke",
                           "points": [tuple(p) for p in points],
                           "colour": colour, "width": width})

    def add_shape(self, shape, box, colour="#8B5CF6", width=4):
        self.items.append({"kind": "shape", "shape": shape,
                           "box": tuple(box), "colour": colour,
                           "width": width})

    def add_text(self, xy, text, colour="#F3F4F6", size=28):
        self.items.append({"kind": "text", "xy": tuple(xy), "text": text,
                           "colour": colour, "size": size})

    def undo(self):
        return self.items.pop() if self.items else None

    def render(self, source_path, out_path):
        from PIL import Image, ImageDraw, ImageFont
        with Image.open(source_path) as img:
            canvas = img.convert("RGB")
        draw = ImageDraw.Draw(canvas)
        for item in self.items:
            if item["kind"] in ("stroke", "eraser"):
                colour = "#FFFFFF" if item["kind"] == "eraser" \
                    else item["colour"]
                if len(item["points"]) > 1:
                    draw.line(item["points"], fill=colour,
                              width=item["width"], joint="curve")
            elif item["kind"] == "shape":
                fn = {"rectangle": draw.rectangle,
                      "ellipse": draw.ellipse,
                      "line": draw.line}.get(item["shape"],
                                             draw.rectangle)
                fn(item["box"], outline=item["colour"],
                   width=item["width"])
            elif item["kind"] == "text":
                try:
                    font = ImageFont.truetype(
                        "/usr/share/fonts/truetype/dejavu/"
                        "DejaVuSans-Bold.ttf", item["size"])
                except Exception:
                    font = ImageFont.load_default()
                draw.text(item["xy"], item["text"], fill=item["colour"],
                          font=font)
        canvas.save(out_path)
        return str(out_path)


def crop_rotate(source_path, out_path, box=None, angle=0):
    from PIL import Image
    with Image.open(source_path) as img:
        out = img.convert("RGB")
        if box:
            out = out.crop(tuple(int(v) for v in box))
        if angle:
            out = out.rotate(angle, expand=True)
        out.save(out_path)
    return str(out_path)
