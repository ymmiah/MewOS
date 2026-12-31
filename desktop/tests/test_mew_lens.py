"""Mew Lens tests: OCR every named language, confidence honesty,
colours, measure, similar, annotate, motion tokens.
OCR tests run for real when tesseract + packs are present; otherwise
they report skipped plainly (never claimed)."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mew_lens_core as lens
import mew_motion as motion

SAMPLES = {  # code: (text, font file, expect substring or script)
    "ben": ("বাংলা ভাষা সুন্দর", "NotoSansBengali-Bold.ttf", "BENGALI"),
    "eng": ("Hello MewOS world", "DejaVuSans-Bold.ttf", "Hello"),
    "ara": ("مرحبا بالعالم", "NotoNaskhArabic-Bold.ttf", "ARABIC"),
    "hin": ("नमस्ते दुनिया", "NotoSansDevanagari-Bold.ttf", "DEVANAGARI"),
    "urd": ("السلام علیکم دنیا", "NotoNaskhArabic-Bold.ttf", "ARABIC"),
    "fra": ("Bonjour le monde", "DejaVuSans-Bold.ttf", "Bonjour"),
    "spa": ("Hola mundo gracias", "DejaVuSans-Bold.ttf", "Hola"),
    "deu": ("Guten Morgen Welt", "DejaVuSans-Bold.ttf", "Guten"),
    "chi_sim": ("你好世界朋友", "NotoSansCJK-Bold.ttc", "CJK"),
    "chi_tra": ("繁體中文朋友", "NotoSansCJK-Bold.ttc", "CJK"),
    "ita": ("Buongiorno mondo", "DejaVuSans-Bold.ttf", "Buongiorno"),
    "som": ("Salaam adduunka", "DejaVuSans-Bold.ttf", "Salaam"),
    "pol": ("Dzień dobry świecie", "DejaVuSans-Bold.ttf", "dobry"),
    "pus": ("سلام نړۍ", "NotoNaskhArabic-Bold.ttf", "ARABIC"),
    "fas": ("سلام دنیا دوست", "NotoNaskhArabic-Bold.ttf", "ARABIC"),
}
FONT_DIRS = ["/usr/share/fonts/truetype/noto",
             "/usr/share/fonts/truetype/dejavu",
             "/usr/share/fonts/opentype/noto"]


def font_path(name):
    for d in FONT_DIRS:
        p = Path(d) / name
        if p.exists():
            return str(p)
    # fall back to any matching family file
    stem = name.split("-")[0]
    for d in FONT_DIRS:
        hits = sorted(Path(d).glob(stem + "*.ttf")) or \
            sorted(Path(d).glob(stem + "*.ttc"))
        if hits:
            return str(hits[0])
    return None


def text_image(text, font, out):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (1100, 240), "white")
    draw = ImageDraw.Draw(img)
    draw.text((40, 70), text, fill="black",
              font=ImageFont.truetype(font, 64))
    img.save(out)
    return out


class TestLanguages(unittest.TestCase):
    def test_required_languages_listed(self):
        for code in lens.REQUIRED:
            self.assertIn(code, lens.LANGUAGES)
        self.assertGreaterEqual(len(lens.LANGUAGES), 110)

    def test_rtl(self):
        for code in ("ara", "urd", "pus", "fas"):
            self.assertIn(code, lens.RTL_LANGS)
        self.assertTrue(lens.is_rtl("مرحبا", "ara"))
        self.assertFalse(lens.is_rtl("Hello", "eng"))


class TestConfidenceHonesty(unittest.TestCase):
    def test_unsure_marked_never_fact(self):
        words = [{"text": "Hello", "conf": 95, "block": 1, "par": 1,
                  "line": 1},
                 {"text": "wrld", "conf": 31, "block": 1, "par": 1,
                  "line": 1}]
        self.assertEqual(lens.mark_unsure(words), "Hello [?wrld]")

    def test_transliteration_extra_not_replacement(self):
        self.assertTrue(lens.transliterate("বাংলা"))


class TestOcrReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.have = set(lens.installed_languages())
        cls.tmp = tempfile.mkdtemp()

    def test_each_named_language(self):
        if not shutil.which("tesseract"):
            self.skipTest("tesseract not installed on this machine")
        passed, failed, skipped = [], [], []
        for code, (text, font_name, expect) in SAMPLES.items():
            font = font_path(font_name)
            if (code not in self.have and code not in lens.LANG_FALLBACK) or not font:
                skipped.append(code)
                continue
            img = text_image(text, font,
                             str(Path(self.tmp) / f"{code}.png"))
            res = lens.ocr(img, code)
            ok = res["ok"] and res["words"] and (
                expect in res["text"] or expect == res["script"])
            (passed if ok else failed).append(
                f"{code}:{res['text']!r} conf={res['mean_conf']}")
        print(f"\nOCR languages passed {len(passed)}/{len(SAMPLES)} "
              f"failed {failed} skipped {skipped}")
        self.assertEqual(failed, [])
        self.assertGreaterEqual(len(passed), 12)

    def test_auto_detect_bangla_and_english(self):
        if not shutil.which("tesseract"):
            self.skipTest("tesseract not installed")
        for code in ("ben", "eng"):
            text, font_name, _ = SAMPLES[code]
            img = text_image(text, font_path(font_name),
                             str(Path(self.tmp) / f"auto-{code}.png"))
            res = lens.ocr(img, "auto")
            self.assertTrue(res["words"], code)
            self.assertTrue(all("conf" in w for w in res["words"]))


class TestColoursSizeMeasure(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        from PIL import Image
        self.img = str(Path(self.tmp) / "c.png")
        Image.new("RGB", (100, 50), (139, 92, 246)).save(self.img)

    def test_colour_codes(self):
        c = lens.colour_codes((139, 92, 246))
        self.assertEqual(c["hex"], "#8B5CF6")
        self.assertEqual(c["rgb_text"], "rgb(139, 92, 246)")
        self.assertTrue(c["hsl_text"].startswith("hsl(258"))

    def test_palette_and_pixel(self):
        pal = lens.smart_palette(self.img, 4)
        self.assertEqual(pal[0]["hex"], "#8B5CF6")
        self.assertEqual(lens.pixel_colour(self.img, 5, 5)["hex"],
                         "#8B5CF6")

    def test_facts_and_measure(self):
        facts = lens.image_facts(self.img)
        self.assertEqual((facts["width"], facts["height"]), (100, 50))
        self.assertGreater(facts["file_bytes"], 0)
        m = lens.measure(254, dpi=254)
        self.assertEqual(m["cm"], 2.54)
        self.assertIsNone(lens.measure(100)["cm"])  # no fake cm
        box = lens.bbox_size((0, 0, 100, 50), px_per_cm=10)
        self.assertEqual(box["width"]["cm"], 10.0)


class TestSimilarAnnotateWeb(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        from PIL import Image
        Image.new("RGB", (64, 64), (10, 20, 30)).save(self.tmp / "a.png")
        Image.new("RGB", (64, 64), (10, 20, 30)).save(self.tmp / "b.png")
        Image.new("RGB", (64, 64), (240, 240, 240)).save(
            self.tmp / "c.png")

    def test_similar_and_duplicates(self):
        found = lens.similar_images(str(self.tmp / "a.png"),
                                    [str(self.tmp)])
        self.assertTrue(any(f["path"].endswith("b.png") for f in found))
        groups = lens.duplicates([str(self.tmp)])
        self.assertEqual(len(groups), 1)

    def test_annotate_copy_original_untouched(self):
        before = (self.tmp / "a.png").read_bytes()
        ann = lens.Annotation()
        ann.add_stroke([(1, 1), (50, 50)])
        ann.add_shape("rectangle", (5, 5, 40, 40))
        ann.add_text((8, 8), "Mew")
        ann.undo()
        out = ann.render(str(self.tmp / "a.png"),
                         str(self.tmp / "copy.png"))
        self.assertTrue(Path(out).exists())
        self.assertEqual((self.tmp / "a.png").read_bytes(), before)

    def test_web_urls_no_api(self):
        urls = lens.web_search_urls("https://example.com/x y.jpg")
        self.assertIn("lens.google.com/uploadbyurl", urls["Google Lens"])
        self.assertIn("tineye.com", urls["TinEye"])
        self.assertEqual(len(urls), 4)

    def test_barcode_honest(self):
        res = lens.read_barcode_qr(str(self.tmp / "a.png"))
        self.assertIn("codes", res)  # ok or honest unavailable


class TestMotion(unittest.TestCase):
    def test_tokens_150_300(self):
        for name in ("popup_in", "popup_out", "fade", "slide",
                     "scale", "page", "micro"):
            self.assertTrue(150 <= motion.TOKENS[name] <= 300, name)

    def test_reduced_motion(self):
        os.environ["MEWOS_REDUCED_MOTION"] = "1"
        try:
            self.assertEqual(motion.duration("popup_in"), 0)
        finally:
            del os.environ["MEWOS_REDUCED_MOTION"]


if __name__ == "__main__":
    unittest.main()
