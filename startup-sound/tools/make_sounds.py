#!/usr/bin/env python3
"""MewOS startup sound family — own composition, pure synthesis, no samples.

Warm rising chime built from sine partials with gentle decay,
a soft stereo spread and a simple feedback-delay room tail.
Python standard library only.
"""
import math, struct, wave, os

SR = 48000
OUT = os.path.join(os.path.dirname(__file__), "..", "sounds")
os.makedirs(OUT, exist_ok=True)

# Note frequencies (Hz)
N = {"C5": 523.25, "D5": 587.33, "E5": 659.25, "G5": 783.99,
     "A5": 880.00, "C6": 1046.50, "E6": 1318.51, "G4": 392.00,
     "E4": 329.63, "C4": 261.63, "A4": 440.00}

def tone(buf, start, freq, dur, gain, brightness=1.0, pan=0.0):
    """Add one warm chime note into stereo float buffer (list of [l, r])."""
    s0 = int(start * SR)
    n = int(dur * SR)
    # partials: (multiple, weight) — weights fall fast = warm, not harsh
    partials = [(1, 1.0), (2, 0.38 * brightness), (3, 0.14 * brightness),
                (4, 0.05 * brightness), (5.01, 0.02 * brightness)]
    lg = gain * math.sqrt((1 - pan) / 2) * math.sqrt(2)
    rg = gain * math.sqrt((1 + pan) / 2) * math.sqrt(2)
    for i in range(n):
        idx = s0 + i
        if idx >= len(buf):
            break
        t = i / SR
        attack = min(1.0, t / 0.012)               # 12 ms soft attack, no click
        env = attack * math.exp(-3.2 * t / dur)    # gentle exponential decay
        v = 0.0
        for mult, w in partials:
            v += w * math.sin(2 * math.pi * freq * mult * t)
        v *= env
        buf[idx][0] += v * lg
        buf[idx][1] += v * rg

def room(buf, wet=0.16):
    """Simple stereo feedback-delay tail for a premium room feel."""
    delays = [(int(0.113 * SR), 0.32), (int(0.167 * SR), 0.24),
              (int(0.229 * SR), 0.16)]
    src = [row[:] for row in buf]
    for d, fb in delays:
        for i in range(d, len(buf)):
            buf[i][0] += wet * fb * src[i - d][1]   # cross-feed L/R
            buf[i][1] += wet * fb * src[i - d][0]

def render(name, seconds, notes, peak_target=0.72, wet=0.16):
    buf = [[0.0, 0.0] for _ in range(int(seconds * SR))]
    for start, note, dur, gain, bright, pan in notes:
        tone(buf, start, N[note], dur, gain, bright, pan)
    room(buf, wet)
    # short fade-out to true silence
    fade = int(0.08 * SR)
    for i in range(fade):
        k = 1 - i / fade
        buf[-1 - i][0] *= k
        buf[-1 - i][1] *= k
    peak = max(max(abs(l), abs(r)) for l, r in buf)
    scale = peak_target / peak if peak > 0 else 1.0
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        frames = b"".join(
            struct.pack("<hh",
                        max(-32767, min(32767, int(l * scale * 32767))),
                        max(-32767, min(32767, int(r * scale * 32767))))
            for l, r in buf)
        w.writeframes(frames)
    print(f"{name}.wav  {seconds:.2f}s  peak_before_norm={peak:.3f}")
    return path

# --- Mew Chime (default): gentle rising C-E-G-C, warm pad root underneath
render("mewos-startup", 2.6, [
    (0.00, "C4", 2.4, 0.20, 0.6, 0.0),
    (0.05, "C5", 1.9, 0.42, 1.0, -0.25),
    (0.34, "E5", 1.8, 0.42, 1.0, -0.08),
    (0.63, "G5", 1.7, 0.44, 1.0, 0.10),
    (0.95, "C6", 1.55, 0.46, 0.95, 0.25),
    (0.95, "E5", 1.4, 0.16, 0.7, -0.15),
], peak_target=0.72)

# --- Soft Paw: quieter, shorter, two soft notes + root
render("mewos-startup-soft-paw", 1.7, [
    (0.00, "C4", 1.6, 0.16, 0.5, 0.0),
    (0.05, "E5", 1.3, 0.34, 0.75, -0.15),
    (0.42, "G5", 1.2, 0.36, 0.75, 0.15),
], peak_target=0.5, wet=0.12)

# --- Violet Rise: brighter, wider arpeggio up to E6 shimmer
render("mewos-startup-violet-rise", 2.8, [
    (0.00, "C4", 2.6, 0.18, 0.7, 0.0),
    (0.05, "C5", 1.9, 0.40, 1.35, -0.35),
    (0.30, "E5", 1.8, 0.40, 1.35, -0.15),
    (0.55, "G5", 1.8, 0.42, 1.35, 0.05),
    (0.82, "C6", 1.8, 0.44, 1.3, 0.25),
    (1.12, "E6", 1.5, 0.30, 1.2, 0.4),
], peak_target=0.74, wet=0.2)

# --- Login companion: short two-note welcome (plays after sign-in)
render("mewos-login", 1.3, [
    (0.00, "G4", 1.2, 0.18, 0.6, 0.0),
    (0.04, "G5", 1.0, 0.38, 0.95, -0.12),
    (0.32, "C6", 0.9, 0.40, 0.95, 0.12),
], peak_target=0.62)

# --- Shutdown companion: gentle descending C-G-E, settles down
render("mewos-shutdown", 1.9, [
    (0.00, "C4", 1.8, 0.18, 0.55, 0.0),
    (0.04, "C6", 1.2, 0.36, 0.85, 0.18),
    (0.38, "G5", 1.2, 0.36, 0.85, 0.0),
    (0.74, "E5", 1.1, 0.34, 0.8, -0.18),
], peak_target=0.6, wet=0.14)
print("done")
