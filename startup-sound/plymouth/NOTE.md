# Plymouth boot splash and sound — honest note

The MewOS Plymouth theme (branding/plymouth/mewos/) shows our animated
cat, wordmark and progress bar from power-on. Plymouth itself has no
reliable audio output on most systems — the sound stack is not up that
early, and many machines are muted until the login screen.

So the MewOS startup sound plays at the first moment it honestly can:

1. **Login screen (SDDM)** — the chime plays as our branded login
   appears, via `sddm/sound-hook.qml`, when the greeter has audio.
2. **After sign-in (autostart)** — if the login screen was silent,
   `autostart/mewos-play-startup-sound` plays it once at desktop
   start. A per-boot marker stops it playing twice.
3. **Login companion** (`mewos-login`) is the short two-note welcome
   for unlocks and later sign-ins, so the full chime is a once-per-boot
   moment, not a repeated annoyance.

No fake "boot sound" claim: branding from power-on, sound from the
login screen. Verify audio timing in the VM before claiming either.
