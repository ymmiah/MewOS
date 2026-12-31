#!/usr/bin/env python3
"""Preview: MewOS boot branding + startup sound waveform + settings."""
import wave, struct
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 2560, 1600
BASE = "/home/hatch/workspace/mewos"
F = "/usr/share/fonts/truetype/noto/NotoSans-%s.ttf"
def font(style, size):
    try: return ImageFont.truetype(F % style, size)
    except Exception: return ImageFont.truetype(F % "Regular", size)

img = Image.open(f"{BASE}/branding/wallpapers/mewos-wallpaper-violet.jpg").convert("RGB")
img = img.resize((W, H)).filter(ImageFilter.GaussianBlur(6))
dark = Image.new("RGB", (W, H), (13, 17, 23))
img = Image.blend(img, dark, 0.62)
d = ImageDraw.Draw(img, "RGBA")
VIOLET, WHITE, MUTED = (139, 92, 246), (243, 244, 246), (190, 196, 210)

# cat logo + wordmark
cat = Image.open(f"{BASE}/branding/logo/png/mewos-cat-light-512.png").convert("RGBA")
cat = cat.resize((360, 360))
img.paste(cat, (W//2 - 180, 120), cat)
d.text((W//2, 560), "MewOS", font=font("Bold", 130), fill=WHITE, anchor="mm")
d.text((W//2, 640), "by Mewlith", font=font("Regular", 40), fill=MUTED, anchor="mm")

# waveform of the real default chime
w = wave.open(f"{BASE}/startup-sound/sounds/mewos-startup.wav")
n, ch = w.getnframes(), w.getnchannels()
data = struct.unpack("<%dh" % (n * ch), w.readframes(n))
mono = [abs(data[i]) / 32767 for i in range(0, len(data), ch)]
bars, x0, x1, ymid, ymax = 140, 330, W - 330, 880, 150
step = len(mono) // bars
d.rounded_rectangle([x0 - 60, ymid - 215, x1 + 60, ymid + 215], 40,
                    fill=(20, 24, 34, 200), outline=(139, 92, 246, 120), width=3)
for b in range(bars):
    peak = max(mono[b*step:(b+1)*step])
    x = x0 + (x1 - x0) * b / bars
    h = max(6, peak * ymax)
    d.rounded_rectangle([x, ymid - h, x + 7, ymid + h], 4, fill=VIOLET + (255,))
d.text((W//2, ymid + 170), "Mew Chime — our startup sound · 2.6 seconds",
       font=font("SemiBold", 46), fill=WHITE, anchor="mm")

# variant + settings cards
cards = [("Mew Chime", "Default · warm chime", True),
         ("Soft Paw", "Quieter · shorter", False),
         ("Violet Rise", "Brighter · wider", False)]
cw, gap, cy = 620, 50, 1240
total = cw * 3 + gap * 2
for i, (name, desc, on) in enumerate(cards):
    x = (W - total)//2 + i * (cw + gap)
    d.rounded_rectangle([x, cy, x + cw, cy + 190], 32,
                        fill=(24, 28, 40, 225),
                        outline=VIOLET + (255,) if on else (90, 98, 120, 160),
                        width=5 if on else 2)
    d.ellipse([x + 45, cy + 55, x + 125, cy + 135], fill=VIOLET + (255,))
    d.polygon([(x+72, cy+72), (x+72, cy+118), (x+108, cy+95)], fill=WHITE)
    d.text((x + 160, cy + 62), name, font=font("Bold", 52), fill=WHITE)
    d.text((x + 160, cy + 125), desc, font=font("Regular", 36), fill=MUTED)
    if on:
        d.text((x + cw - 45, cy + 45), "IN USE", font=font("Bold", 32),
               fill=VIOLET, anchor="ra")

d.text((W//2, 1505), "Settings - Sound - Startup: on/off · volume · choose your sound",
       font=font("Regular", 42), fill=MUTED, anchor="mm")
d.text((60, 60), "PROTOTYPE SCREEN — CONCEPT", font=font("Bold", 34),
       fill=(255, 210, 120))
img.save(f"{BASE}/screens/mewos-36-startup-sound.png")
print("saved mewos-36-startup-sound.png", img.size)
