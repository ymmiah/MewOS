# MewOS startup sound

Our own sound for starting MewOS, composed and generated with code
(`tools/make_sounds.py`, Python standard library, sine-partial
synthesis, no samples, no third-party audio). Warm rising chime,
gentle attack, soft stereo spread, small room tail — premium, not harsh.

## The sounds (`sounds/`, WAV 48 kHz stereo + OGG Vorbis)

| File | What | Length | Peak | RMS | Clipped |
|---|---|---|---|---|---|
| `mewos-startup` | **Mew Chime** (default) — C–E–G–C rising | 2.60 s | 0.720 (−2.9 dBFS) | −16.6 dBFS | 0 |
| `mewos-startup-soft-paw` | **Soft Paw** — quieter, shorter | 1.70 s | 0.500 (−6.0 dBFS) | −19.4 dBFS | 0 |
| `mewos-startup-violet-rise` | **Violet Rise** — brighter, wider | 2.80 s | 0.740 (−2.6 dBFS) | −16.0 dBFS | 0 |
| `mewos-login` | Login companion — two-note welcome | 1.30 s | 0.620 (−4.2 dBFS) | −17.9 dBFS | 0 |
| `mewos-shutdown` | Shutdown companion — settles down | 1.90 s | 0.600 (−4.4 dBFS) | −17.1 dBFS | 0 |

All five verified: exact durations above, zero clipped samples,
DC offset under 0.000003, OGG durations match WAV exactly.

## Where each plays

- **Power-on:** MewOS branding (Plymouth animated cat + wordmark).
  Plymouth itself is silent on most systems — see `plymouth/NOTE.md`.
- **Login screen:** Mew Chime as our branded SDDM login appears
  (`sddm/sound-hook.qml`, needs QtMultimedia + audio in the greeter).
- **After sign-in:** autostart player plays the chosen variant once
  if the login screen was silent (`autostart/`).
- **Unlock / later sign-ins:** short `mewos-login` welcome.
- **Shutdown:** `mewos-shutdown` via the sound theme's
  `desktop-logout` name.

## Customisable — Settings → Sound → Startup (design)

- On/off toggle (default on)
- Volume slider (default 80%)
- Choose your sound: Mew Chime (in use) / Soft Paw / Violet Rise,
  each with a play button to hear it first
- Choice stored in `~/.config/mewos/sound.conf`
  (`ENABLED`, `VARIANT`, `VOLUME`), read by the autostart player

## Files

- `sounds/` — WAV + OGG masters
- `sound-theme/mewos/` — freedesktop sound theme (`index.theme` +
  `stereo/` with `desktop-login`, `desktop-logout` and MewOS names)
- `autostart/` — KDE autostart `.desktop` + player script
- `sddm/sound-hook.qml` — login-screen hook for the MewOS SDDM theme
- `plymouth/NOTE.md` — why the sound starts at login, honestly
- `install-startup-sound.sh` — run inside the VM with sudo; includes
  rollback instructions
- `tools/` — sound synthesis + preview render scripts
- Preview: `../screens/mewos-36-startup-sound.png` (prototype screen,
  waveform is the real Mew Chime)

## Honest limits

- Not installed in the VM yet; nothing here has been heard on the VM.
- Plymouth boot splash is silent (normal); sound begins at the login
  screen at the earliest, and only if the greeter has working audio —
  otherwise after sign-in via autostart. Verify in the VM.
- Settings screen is a design; the config file + player already honour
  on/off, variant and volume.
- Yasin has not heard or approved the chime yet — variants exist so he
  can pick by ear.
