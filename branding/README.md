# MewOS branding pack

30 December 2026. Yasin's direction: our name, our logo, our
branding, with animation, on the installer, boot and login
screens. Own artwork and code, Midnight Line style, violet
#8B5CF6 on dark #0D1117, large text.

## What is here

- `logo/` — cat logo and "MewOS by Mewlith" wordmark, light,
  dark, violet and badge variants (SVG), PNG exports 64–1024
  (cat) and 720/1440 (wordmark).
- `plymouth/mewos/` — boot theme: blinking, gently bobbing cat,
  wordmark, violet progress bar, pulsing dots, status text,
  disk-unlock password prompt.
- `sddm/mewos/` — login theme (QML): wallpaper, animated cat,
  large user/password fields, session selector, restart and
  shut down, plain-English login error.
- `calamares/mewos/` — installer branding: `branding.desc`,
  animated 4-slide slideshow (Welcome to MewOS, AutoMoto built
  in, your apps side by side, updates that respect you), logo,
  wordmark, wallpaper, stylesheet colours.
- `wallpapers/` — violet and city wallpapers (WebP + JPG), plus
  logo-watermark variants.
- Preview screens (labelled prototype, not the VM):
  `../screens/mewos-19-boot-splash.png`,
  `../screens/mewos-20-login.png`,
  `../screens/mewos-21-installer-branded.png`.

## Install order inside the VM

Copy this whole `branding/` folder into the VM first (shared
folder, USB image, or download), then as root, in this order:

1. **Login:** `sh sddm/install-sddm.sh` → log out to verify.
2. **Boot:** `sh plymouth/install-plymouth.sh` → reboot to
   verify the animated cat and progress bar.
3. **Installer:** `sh calamares/install-calamares-branding.sh`,
   set `branding: mewos` in `/etc/calamares/settings.conf` →
   next ISO/installer run shows MewOS branding and slideshow.
4. **Wallpapers:** copy `wallpapers/*.jpg` to
   `/usr/share/wallpapers/MewOS/` and set as default.

Each step is verified before the next: screenshot, exact
pass/fail. If a theme breaks its screen, remove its config
file (`/etc/sddm.conf.d/mewos.conf`, or
`plymouth-set-default-theme` back to the previous theme and
`update-initramfs -u`) and the system returns to stock.

## Honest limits

- Nothing here is installed in the VM yet. These are theme
  files and preview renders, proven only as files.
- Plymouth, SDDM and Calamares versions in Ubuntu 26.04 LTS with KDE Plasma 6 must
  be verified in the VM before install; QML imports and the
  Plymouth script API are written to the long-stable interfaces
  but unproven on that exact build.
- The installer the user sees today is still the stock
  the base system one until the branded Calamares config ships in our
  own ISO (v0.5). Branding an already-running live installer
  from inside is not the route.
- Base system names and licences stay credited in About and
  licence screens only; user-facing screens say MewOS.
  Trademark/legal clearance for the name is still outstanding.

## Installer links: Donate, Support, bug report

Yasin spotted Donate, support and bug-report links plus the
base name/logo in the live installer. All are covered:

| Installer element | Controlled by | MewOS value |
|---|---|---|
| Donate button URL | `strings.donateUrl` in `branding.desc` | `mewlith.com/support-mewlith` (placeholder) |
| Support button URL | `strings.supportUrl` | `mewlith.com/mewos/support` (placeholder) |
| Bug/known-issues URL | `strings.knownIssuesUrl` | `mewlith.com/mewos/report-a-bug` (placeholder) |
| Release notes URL | `strings.releaseNotesUrl` | `mewlith.com/mewos/releases` (placeholder) |
| Product link URL | `strings.productUrl` | `mewlith.com/mewos` (placeholder) |
| Which buttons show | `showDonateUrl`, `showSupportUrl`, `showKnownIssuesUrl`, `showReleaseNotesUrl` in `modules/welcome.conf` (see `calamares/welcome-links.conf`) | All shown, all Mewlith; set false or empty URL to hide |
| Window title, sidebar, welcome text | `strings.productName`, `shortProductName`, `versionedName` | MewOS / MewOS 0.1 |
| Bootloader menu entry | `strings.bootloaderEntryName` | MewOS |
| Sidebar logo, window icon, welcome artwork | `images.productLogo`, `productIcon`, `productWelcome`, `productBanner` | MewOS cat / wordmark |
| Slideshow | `slideshow: show.qml` | MewOS slides, animated |

Honest limits: branding files control the URLs, names, images
and colours, but the button **labels** ("Donate", "Support",
"Known issues" style wording) come from the Calamares welcome
module's own translations. Exact labels like "Support
Mewlith" or "Report a bug to Mewlith" need a small patch/fork
of that module (or a translation override) in our ISO build —
branding files alone cannot rename the labels. The same
applies to any base-system wording baked into module text
outside branding strings. Placeholder URLs must become real
pages before any public ISO; a dead support link is worse
than a hidden button.
