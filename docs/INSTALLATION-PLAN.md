# MewOS — Integration and Installation Plan

30 December 2026. How MewOS becomes an installable operating
system, and how the installation process is managed.

## The short answer

MewOS is not built from zero. It is built in layers, centralised:

```
User's computer
  └─ Base System module        Linux kernel, drivers, firmware
       └─ Shell module          KDE Plasma 6 + Mew Combined layout
            └─ Mewlith Centre   AutoMoto, Design System, Updates,
                                Permissions, Storage, Notifications
                 └─ Modules     Documents, Developer, MewPaw,
                                App Router, Media, Files/Settings
```

Each layer is a signed package in our own repository. The ISO is
just the delivery van: it carries the base + centre + modules and
our installer. After installation, the Update Engine manages every
module separately, exactly as approved in the centralised design.

## Routes compared (evidence, licences, cost)

| Route | How it works | Strength | Weakness | Cost |
|---|---|---|---|---|
| Remaster an existing ISO (Cubic-style) | Unpack Ubuntu ISO, add Mew packages, repack | Fastest first ISO | Hard to reproduce, fragile, manual | Free |
| Reproducible ISO build + Calamares installer | Build script makes the ISO from package lists; Calamares (KDE's installer framework, modular, used by KDE-based systems) runs our branded install steps | Reproducible in CI, modular installer steps, dual-boot and encryption handled, our own branding and extra steps as installer modules | More build work up front | Free, open source |
| Atomic image (bootc) + Anaconda | Whole OS is one container image; installer deploys it; updates swap the image with rollback | Best update/rollback story long term | Mac-app layer support unproven on that base today; bigger jump | Free, open source |
| Autoinstall on stock Ubuntu | User installs Ubuntu, then a script adds Mew | No ISO to maintain | Not our OS, not our installer, weak first impression | Free |

## Recommendation, level by level

**Level 1, v0 prototype in a VM (now):** no ISO yet. Install
Ubuntu 26.04 LTS + KDE Plasma 6 in a virtual machine, then install
the Mewlith Centre and modules from our package repository with
one script. Prove AutoMoto, the app router and module updates.
This proves the risky parts before ISO work.

**Level 2, v0.5 installable ISO:** reproducible ISO build in CI
plus Calamares as the Mew installer, branded, with our own
installer steps added as modules: layout choice (Combined
default), icon pack, AutoMoto setup, accessibility. Modules ship
as signed packages; the same repository serves installation and
later updates, so install and update are one managed system.

**Level 3, v1 product:** only if v0/v0.5 prove out, evaluate the
atomic bootc image for whole-base rollback. Because everything is
centralised and modular, only the Base System module and the
installer engine change; the centre, modules, design and user
data carry over untouched.

## How integration works, piece by piece

- **Base System module:** kernel, drivers, Wi-Fi/GPU firmware,
  Secure Boot shim so it boots on normal PCs without BIOS changes.
- **Shell module:** KDE Plasma 6 Wayland session with the Mew
  Combined layout as default; Windows-like and Mac-like are layout
  options in the Central Design System, not separate desktops.
- **Mewlith Centre:** system services (AutoMoto, Update Engine,
  Permissions, Storage, Notifications) plus the Central Design
  System tokens every app reads.
- **Feature modules:** Document Studio, Developer Studio, MewPaw,
  App Router, Media, Files/Settings. Each declares the centre
  version it needs; incompatible combinations are refused plainly.
- **App Router integration:** file-type handlers registered
  centrally, so double-clicking .exe, .dmg, .apk, .deb routes
  correctly from day one.
- **Same core everywhere:** the AutoMoto module is the same
  Mewlith Core that ships to Windows, macOS and Linux, same
  version, same day.

## The installation process, for the user

1. **Download** the MewOS ISO and our USB writer (Windows, macOS,
   Linux). The writer verifies the ISO signature and checksum
   before writing. No account needed.
2. **Boot from USB.** Try MewOS live first, nothing changed on the
   computer, or install straight away.
3. **Welcome:** language, keyboard, large text and voice guidance
   from AutoMoto from the first screen.
4. **Layout and look:** Combined (default), Windows-like or
   Mac-like; Midnight Line icons in use, other packs one tap away.
5. **Disk, plain English:** Erase and install / Install alongside
   Windows (dual boot) / Manual for experts. Backup warning before
   anything destructive. BitLocker and Windows state detected and
   explained, never silently broken.
6. **Encryption:** on by default offer, recovery key shown once
   with save/print options.
7. **Your account and AutoMoto:** name, password or PIN,
   fingerprint/face where hardware allows, assistant name and
   voice, privacy choices. No account required.
8. **Install:** progress out of 100, what is happening in plain
   words, works fully offline because modules are on the ISO;
   online installs fetch the newest module versions instead.
9. **First boot:** health check with exact pass/fail counts,
   drivers confirmed, snapshot taken as the rollback point,
   Update Centre shows every module and its version.

## How we manage it behind the scenes

- **One build pipeline:** CI builds the ISO from package lists,
  signs it, publishes checksum and signature. No hand-made ISOs.
- **One repository:** installation and updates use the same signed
  module repository and central registry (`central/modules.json`
  is the prototype of that registry).
- **Staged rollout:** Preview channel first, Stable after health
  checks pass; feature flags can switch a feature off instantly.
- **Recovery:** recovery entry in the boot menu, snapshot rollback
  per module and for the base, repair from the same USB stick,
  installer log saved in plain English for support.
- **Unattended/business installs:** answer-file support so a
  school or company can install many machines identically.
- **No telemetry by default.** Install reports only if the user
  chooses to send one.

## Proof gates before any installable claim

1. ISO boots in a VM, screenshot. Install to empty virtual disk.
2. Dual-boot install beside Windows in a VM, both still boot.
3. Encrypted install, reboot, unlock, recovery key works.
4. Offline install completes; online install gets newest modules.
5. Secure Boot on, system boots without BIOS changes.
6. First-boot health check exact counts; snapshot rollback proven.
7. One module updated alone after install; others untouched,
   verified by version list before and after.
8. Real hardware test on Yasin's PC only with his explicit say-so,
   after VM gates pass. Nothing is claimed before its gate passes.
