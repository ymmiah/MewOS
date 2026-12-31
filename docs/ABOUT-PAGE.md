# MewOS About Page — Spec

Designed 30 December 2026 at Yasin's direction: the stock
installer's About dialog (plain, third-party name, version and
copyright) is replaced by an attractive MewOS About with all
our information on it.

Screens (labelled prototype, 2560×1600, Midnight Line, large
text, animated bobbing cat):

- `screens/mewos-32-about.png` — full About page
- `screens/mewos-33-installer-about.png` — installer About
  dialog over the Installing page
- HTML sources in `screens-html/mewos-32-about.html` and
  `screens-html/mewos-33-installer-about.html`

## Where About appears

One About, same content everywhere, sized to fit:

1. **Installer** — About button in the installer footer opens
   the dialog version over whatever step is showing, including
   Installing. Closing it never interrupts the install.
2. **Settings → About** — the full page, plus Open-source
   licences underneath.
3. **AutoMoto** — "About MewOS" by voice or typing opens the
   full page; AutoMoto can also read it aloud.
4. **Each program** — About in its own menu shows that
   program's card first, then the same MewOS information.

## What is on it

- Cat logo (animated), MewOS wordmark,
  **Build. Automate. Evolve.**
- Version line: "MewOS 1.0 with Mewlith 5.8.0" — MewOS
  version and the one Mewlith Core version, same number on
  every system. Screen values are labelled examples.
- What MewOS is, in plain English: best of Mac and Windows
  combined, AutoMoto built in, apps side by side, no ads, no
  account needed, no tracking by default.
- **Our programs** with Midnight Line icons: AutoMoto,
  MewPaw ("Browse safe. Stay private."), Mew Media Player,
  Document Studio, Developer Studio, Backup. Tapping a card
  opens that program (installed) or its page in the Update
  Centre (not installed).
- **This device** cards: device name, memory, storage,
  display. Screen values are labelled examples.
- **Update status**: up to date / update ready / security
  update, last checked, channel (Stable/Preview), with
  Check for updates and Update Centre buttons.
- **Buttons**: Support Mewlith, MewOS Support, Report a bug,
  GitHub. These replace the stock Donate / Support / bug
  links everywhere, installer included.
- **Copy system information** button (see format below).
- **Credits line** (small, at the bottom): MewOS by Mewlith,
  mewlith.com, AGPL-3.0-only, and the open-source foundations
  credit with a route to full licence texts.

## Live data vs static

Live, read from the device at open time:

- MewOS version, Mewlith Core version, module versions
- Device name, memory, storage total/free, display size
- Update status, last checked, channel
- Which of our programs are installed, and their versions

Static, shipped in the signed About content pack:

- Logo, wordmark, tagline, plain-English description
- Program names, icons and one-line descriptions
- Button labels and destinations
- Credits wording and licence route

## Copy system information format

Plain text, one fact per line, no personal data, nothing the
user has not seen on screen. Example:

```
MewOS 1.0 with Mewlith 5.8.0
Device: mewos · Memory: 16 GB · Storage: 512 GB (210 GB free)
Display: 2560 × 1600 · Channel: Stable · Updates: up to date
AutoMoto 5.8.0 · MewPaw 0.2.1 · Mew Media Player 0.1.0
Document Studio 5.8.0 · Developer Studio 5.8.0 · Backup 1.0.0
```

(Example values.) The user pastes it into a bug report
themselves; About never sends anything anywhere.

## Credits and legal rules

- Our name, logo and branding lead everywhere a user looks.
- Base open-source credits live in exactly two places: the
  small credits line at the bottom of About, and Settings →
  About → Open-source licences with full licence texts.
- Credits are honest and complete: Linux kernel, KDE Plasma,
  Calamares installer framework and every other shipped free
  component, each under its own licence. Nothing hidden,
  nothing inflated.
- MewOS code is AGPL-3.0-only. Names and artwork are
  Mewlith's own; trademark clearance is still outstanding and
  must be settled before public release.
- Third-party product names never appear as if they were
  ours, and their Donate/Support/bug links never ship.

## Updating links and news from GitHub

About content (description, program cards, button
destinations, news line) lives in our GitHub as a signed
content pack, same mechanism as the Installing page:

1. Edit the pack in GitHub, bump its version.
2. Tag (Yasin's call) → CI signs the pack → central registry.
3. Devices fetch, verify signature and checksums, cache.
4. Newer signed pack replaces About content with no OS update.
5. Offline or fetch failure: the bundled/cached pack shows;
   About always opens.

Version numbers, device facts and update status are never
taken from the pack — they are always read live from the
device, so a stale or tampered pack cannot fake them.

## Honest limits

- Both screens are labelled prototypes; no About page is
  built into a running MewOS yet, and the stock installer
  About remains until our branded installer ships in the ISO.
- Version, device and storage values on the screens are
  labelled examples, not measurements.
- Placeholder destinations (mewlith.com pages, GitHub repo)
  must become real before any public ISO.
- The installer About dialog wording needs our installer
  module/branding in the ISO build; branding files alone do
  not rewrite every stock dialog.
- Trademark clearance for MewOS/Mewlith names outstanding.
