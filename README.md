# MewOS by Mewlith

**Build. Automate. Evolve.**

MewOS is our operating system with **AutoMoto built in** — not an
add-on. One shared Mewlith Core, one version number, updated at
the same time on MewOS, Windows, macOS and Linux. Everything is
centralised: each part is its own signed module and updates
alone, never the whole system for one feature.

## Honest status

- **v0 prototype.** Not a finished product, no release yet.
- Base: Ubuntu 26.04 LTS with KDE Plasma 6, proved in a virtual
  machine; VM proof of the centre and modules is in progress.
- Layout: **Mew Combined** by default, Windows-like and Mac-like
  as user options. Icons: **Midnight Line** in use, Violet Glass
  and Mono Paw as options. Everything customisable.
- Apps: native Linux first, Windows apps in a safe space, Mac
  apps labelled **Preview** until proof gates pass with exact
  counts. No system runs every Windows and Mac app, and we will
  never claim otherwise without proof.
- No ads, no account required, no telemetry by default.
  Large text and accessibility from first boot, including login
  without a keyboard or mouse.

## What is in this repo

- `centre/` — Mewlith Centre update engine: signed registry
  checks, install/update/rollback one module alone, health
  checks with exact pass/fail counts.
- `registry/` — signed module registry prototype (public key
  only; the prototype private key is never in this repo).
- `branding/` — our logo, boot splash, login theme, installer
  branding and wallpapers.
- `installing-page/` — Installing page content pack; pictures
  update from GitHub through the signed registry.
- `startup-sound/` — placeholder startup sounds; the brand-kit
  sound replaces these later.
- `docs/` — architecture, installation, packaging, backup,
  security updates, installer sections, modern login, Welcome
  Centre, About and finish screen plans.
- `screens/` — labelled prototype screens, not a running system.
- `vm-install.sh` — install the centre and Media module inside
  the v0 VM and prove health, update-alone and rollback.
- `vm-branding.sh` — apply MewOS branding inside the v0 VM:
  boot splash, login screen, wallpaper, startup sound, computer
  name, stock desktop icons removed. Exact pass/fail counts.

Modules include AutoMoto, MewPaw browser, Mew Media Player
(https://github.com/ymmiah/MewMedia), Document Studio,
Developer Studio and Backup to your own cloud.

## Try it in a VM

Install Ubuntu 26.04 LTS with KDE Plasma 6 in a virtual machine,
then inside the VM:

```bash
git clone https://github.com/ymmiah/MewOS.git
cd MewOS
bash vm-install.sh
```

The script installs the centre to `/opt/mewlith`, installs the
Media module from the signed registry, and prints exact health,
update and rollback results. It is safe to run again.

Then apply our branding and reboot:

```bash
bash vm-branding.sh
sudo reboot
```

## Licence

AGPL-3.0-only. See `LICENSE`.

## Support

- Support Mewlith: https://mewlith.com/support-mewlith
- MewOS Support: https://mewlith.com/mewos/support
- Report a bug: https://mewlith.com/mewos/report-a-bug

Placeholder links until the pages are live.

## Mew Combined desktop (VM)
After branding: `bash vm-desktop.sh`, then log out/in. Top menu bar
with cat launcher, clock, AutoMoto; floating dock with Files, MewPaw,
Mew Media Player, Document Studio, Developer Studio, AutoMoto,
Settings, Trash; Midnight colours, large text, our wallpaper.
AutoMoto shows real Mewlith Centre status; chat model comes with
Mewlith Core and is labelled honestly. Modules not installed yet
show a plain coming message — nothing faked.
