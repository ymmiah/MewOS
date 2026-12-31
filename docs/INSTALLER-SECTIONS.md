# MewOS installer sections — every section customised, nicer

30 December 2026. Yasin's direction: customise all sections,
location too, make it more nicer; then, on the live Customize
section, change that too. Screens are prototype concepts at
2560×1600, Midnight Line, violet accent, photographic wallpaper,
glass window, cat logo, large text, plain British English.
No third-party names; only Mewlith footer links, small.

| # | Live section Yasin saw | Our section | What changed | Controlled by |
|---|---|---|---|---|
| 1 | Welcome | Welcome | MewOS logo and wordmark, language cards with British English selected, large-text toggle, AutoMoto voice guidance toggle, footer links Support Mewlith / MewOS Support / Report a bug replacing Donate / support / bug links | Calamares `welcome` module + `branding.desc` strings (`donateUrl`, `supportUrl`, `knownIssuesUrl`) and `welcome.conf` show-keys; large text/voice are our centre settings written by a post-install job |
| 2 | Location | Where you are | World-map panel with London pin, auto-detected Europe — London card with Change, big clock preview 22:29, date format preview 30/12/2026, privacy note that location is not sent to Mewlith | Calamares `locale` module (region/zone, GeoIP) + branding stylesheet; clock/date preview is our QML/branding layer |
| 3 | Keyboard | Keyboard | English (UK) selected card with full key preview, test-typing box, other layouts as cards (US, Urdu, Bengali, Arabic) | Calamares `keyboard` module + branding; key preview is our layer |
| 4 | Customize | Make it yours | Two halves. Look and layout: Mew Combined default / Windows-like / Mac-like cards, icon pack strip (Midnight Line in use, Violet Glass, Mono Paw), accent colour. What to install, our way: Everything (recommended, all Mewlith modules, about 9 GB) / Essentials (centre, browser, media, documents, about 5 GB) / Minimal (desktop and centre only, about 3 GB); module toggle cards with sizes — AutoMoto always, MewPaw Browser 420 MB, Mew Media Player 180 MB, Document Studio 650 MB, Developer Studio 900 MB, Backup 60 MB; plain-English "Drivers and media support" toggle replacing "install additional third-party packages" wording; no third-party app names anywhere | Calamares `netinstall`/`packagechooser` module groups mapped to our signed registry modules; drivers/media toggle maps to the restricted-extras/driver package set in the ISO build; layout/icon/accent written to central tokens by a post-install job. Exact module sizes are design examples until packages are built and measured |
| 5 | Partitions | Disk | Plain cards: Install alongside Windows (recommended when found), Erase everything with backup warning, Manual for experts; 60 GB disk visual bar (Windows 35 GB / MewOS 25 GB); back-up-first row; encryption toggle with recovery key | Calamares `partition` module + branding; backup check and encryption wording are our layer over its LUKS options |
| 6 | Users | You and AutoMoto | Your name, username, password, computer name mewos; Meet AutoMoto card with assistant name and voice choice; privacy choices; no account required, said plainly | Calamares `users` module; assistant name/voice/privacy written to centre settings by a post-install job |
| 7 | Summary | Check | Everything listed plainly with Edit links, including what-to-install and drivers choices; Install MewOS button states exactly what will be written and that Windows is untouched | Calamares `summary` module + branding; Edit jumps need sequence support in our installer build |
| 8 | Install | Installing | Animated bobbing cat, progress out of 100 (64/100 example), plain status lines with ticks, slideshow card "AutoMoto is built in", honest time-left label | Calamares `exec`/`slideshow` branding (`show.qml`); progress and status lines from installer jobs |
| 9 | Finish | Done | Big tick, health check exact counts labelled example (12/12), rollback snapshot note, first update check, Restart now / keep exploring, optional cloud backup setup | Calamares `finished` module; health check and snapshot are centre jobs run before this screen |

## Consistent on every screen

- Sidebar: MewOS cat logo, section names in our words, ticked
  steps done, current step highlighted, step x of 9.
- Large Back/Next buttons; nothing is changed on the computer
  until Install is pressed, said on every screen.
- Footer: MewOS by Mewlith — Build. Automate. Evolve.
- Labelled PROTOTYPE SCREEN — CONCEPT.

## Honest limits

- These are design screens, not the running installer. The live
  VM install still shows the stock sections until our branded
  Calamares config ships in the MewOS ISO.
- Branding files control names, links, images and colours.
  Exact button wording and the extra choices (layout, icons,
  assistant, module toggles) need our installer modules/jobs in
  the ISO build, not branding alone.
- Module sizes, progress, time left and health counts on the
  screens are labelled examples, not measured results.
- Placeholder support/bug URLs must become real pages before
  any public ISO. Base-system credits stay in About/licences.
- Trademark clearance for MewOS/Mewlith names is outstanding.
