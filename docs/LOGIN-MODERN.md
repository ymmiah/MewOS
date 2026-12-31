# MewOS Modern Login — usable with no keyboard or mouse

Direction (Yasin, 30 Dec 2026): lots on the starting/login screen; if the
user has no keyboard, mouse or other way, they can still use the OS from
login; modernise the login options. Our branding and our startup sound on
the starting screen.

Screens (prototype, 2560×1600, Midnight Line, large text):
- `screens/mewos-37-login-modern.png` — main login
- `screens/mewos-38-login-no-keyboard-mouse.png` — touch / voice / face flow
- `screens/mewos-39-login-accessibility.png` — accessibility panel
HTML sources in `screens-html/`, generator `login_modern_screens.py`.

## What Linux login supports today (researched 30 Dec 2026)

- **SDDM + PAM is the foundation.** SDDM is KDE's display manager; every
  sign-in method plugs in as a PAM module in `/etc/pam.d/sddm`. Themes are
  QML, so our login is our own theme on a proven base. Password always
  works as the fallback route.
- **Fingerprint: real and mature.** `fprintd` + `libfprint` enrol and verify
  fingers; PAM integration exists (`pam_fprintd`). Limit: only sensors
  libfprint supports; some laptop readers (especially newer press-type and
  some Goodix/Validity models) have no driver. Concurrent
  fingerprint-plus-password at SDDM still needs extra integration work —
  stock setups often make you press Enter first or wait for a timeout.
- **Face: possible, weaker than phone face unlock.** Howdy-style projects
  use a normal webcam (RGB) with a PAM module; newer work adds IR cameras
  with liveness. RGB-only face can be fooled by a good photo/video more
  easily than IR depth systems. Honest label: convenience unlock, not
  high security, unless the device has an IR camera. Templates must stay
  on the device.
- **PIN: buildable.** A device PIN hashed (Argon2id) and sealed to the TPM
  where present, checked by our own PAM module, with strict lockout. This
  is how Windows Hello PIN works in principle; Linux has no single
  standard PIN login, so this is our module to build and prove.
- **Security key / smartcard: real.** FIDO2 keys work through
  `pam_u2f` / `pam_fido2`-style modules (touch to confirm, optional key
  PIN); smartcards through PKCS#11 PAM modules. Strongest option we offer.
- **Phone unlock (QR): our build.** No standard Linux phone-unlock for
  login. Route: MewOS shows a one-time QR challenge; the Mewlith app on the
  phone (already signed in, biometrics on the phone) signs it; a local
  daemon verifies the signature over the local network / Bluetooth and
  answers PAM. Needs our daemon + phone app; never a cloud password relay.
- **On-screen keyboard at login: exists but flaky.** Plasma has an
  on-screen keyboard and SDDM can show a virtual keyboard (Qt Virtual
  Keyboard / Maliit), but reports show it failing on some SDDM/Wayland
  setups; GDM's is more reliable today. MewOS must bundle and test its own
  big-key keyboard in the greeter — proven in the VM before any claim.
- **Screen reader at login: possible.** Orca + Speech Dispatcher can run
  on the login screen (the greeter user needs its own setting); Plasma
  publishes the desktop to readers. Needs deliberate greeter setup and
  testing, it is not automatic.
- **Switch access / dwell click:** Plasma accessibility provides dwell
  click, mouse keys, sticky/slow keys; full switch scanning at the greeter
  is not standard and is our integration work (scan groups over the login
  options, one switch to step, one to choose, or auto-scan with one).
- **Voice guidance:** no standard. AutoMoto voice at login is our build:
  wake phrase or big touch button, on-device speech for guidance; voice
  navigates and explains, voice alone never unlocks.

## The login screen (screen 37)

- Top bar: MewOS by Mewlith, startup-sound indicator, session/layout
  choice (Mew Combined default, Windows-like, Mac-like).
- Big clock and date, user card with cat avatar, "Talk to AutoMoto" voice
  guidance button.
- Six big sign-in options, all touch-sized: **Face, Fingerprint, PIN pad,
  Password, Phone unlock (QR), Security key.** Only methods the device
  actually has and the user enrolled are shown as ready; others explain
  plainly what is missing ("No fingerprint reader on this device").
- Accessibility bar always visible: on-screen keyboard, large text, high
  contrast, screen reader, switch access.
- Sleep / Restart / Shut down, big and plain.
- Startup sound plays as the login appears (user can turn off; indicator
  shows state, tap to mute).

## No keyboard, no mouse (screen 38)

Every path works with touch, voice, face or switch alone:
- Face scanning state with plain status ("Look at the camera", "Not
  recognised — try PIN"), camera indicator always visible.
- AutoMoto listening state: waveform, what it heard in large text,
  captions; voice opens options and reads the screen, then asks for a real
  factor (face/finger/PIN/key/phone).
- Big touch PIN pad, dwell/switch friendly, shuffled-layout option.
- On-screen keyboard open: big keys, English (UK) first, other layouts,
  works for password and search; switch scanning steps row by row.
- If nothing is plugged in and no touch screen: face, voice guidance,
  phone unlock and security key still get the user in.

## Accessibility panel (screen 39)

Set at login, before signing in, carried into the desktop: text size,
high contrast, screen reader, magnification, switch scanning, dwell
click, captions, reduce motion. Each applies immediately on the login
screen itself so the user can judge it. Settings sync to the user's
desktop accessibility settings after sign-in; greeter keeps its own copy
for next boot.

## Security rules

- Biometrics are **local only**: templates on the device, sealed to TPM
  where present, never uploaded, no cloud face, ever. Deleting the user
  deletes templates.
- Face (RGB) is convenience-grade and labelled so; IR face and fingerprint
  are stronger; security key is strongest. Sensitive actions (payments,
  password change, adding a new sign-in method) still ask for password or
  security key.
- PIN and password fallback always available. Lockout: growing delays
  after failed attempts (PIN, face, finger), then password required;
  plain-English messages, no silent failures.
- Voice never unlocks by itself. Phone unlock needs the phone unlocked
  with its own biometrics/PIN and signs a one-time challenge; QR expires
  in under a minute; lost phone can be revoked in Settings.
- Camera/microphone indicators whenever face or voice is active at login.
- Wallet/keyring honesty: biometric login may still leave the keyring
  locked until password entry; MewOS says so plainly instead of faking it.

## Setup flow (Settings → Sign-in)

1. Password first (the root fallback), then add methods one by one:
   face enrol (several angles, quality check), fingerprint enrol (multiple
   touches), PIN choice, security key registration, phone pairing (QR).
2. Each enrolment ends with a real test ("Try it now") and exact result.
3. Accessibility choices offered in the same place and at first setup.
4. Remove/revoke any method any time; recovery: password + recovery key
   from install; plain warnings before removing the last strong method.

## Honest limits

- Hardware dependent: fingerprint needs a libfprint-supported sensor;
  strong face needs an IR camera; phone unlock needs our phone app;
  security key is a purchase the user chooses.
- Face unlock security is below phone-grade on RGB webcams; labelled
  convenience only.
- The VM cannot prove biometrics: no camera/fingerprint passthrough proof
  yet. PIN pad, on-screen keyboard, voice guidance UI, accessibility
  panel and QR flow are VM-provable; face/finger/key need real hardware
  tests with exact pass/fail counts before any claim.
- SDDM virtual keyboard and greeter screen reader are known-flaky areas;
  our greeter build must prove them, not assume them.
- Screens are prototypes. Nothing here is built into the VM yet.
