# MewOS packaging: installable file for any device

30 December 2026.

## The honest shape

There is no single file that installs on every device. There is
one build pipeline that produces the right signed file per device
type, from the same centre and modules, same version, same day.

| Device | File we ship | Notes |
|---|---|---|
| Windows PC / laptop (Intel/AMD 64-bit) | `MewOS-1.0-x86_64.iso` | Main target. Dual-boot beside Windows or erase. |
| ARM64 laptop / mini PC | `MewOS-1.0-arm64.iso` | Same centre/modules, ARM base. |
| Virtual machine | Same x86_64 ISO | VirtualBox, VMware, Hyper-V. How v0 is proven. |
| Older PC (legacy BIOS) | Same x86_64 ISO | Hybrid ISO boots UEFI and legacy. |
| Apple Silicon Mac | Not at first | Needs separate boot work; never promised until proven. |
| Phone / tablet | Not MewOS | Different product later; no claim. |

## How the ISO is built (never by hand)

```
Module repos (GitHub)          Centre repo
  Media, Documents, MewPaw...    AutoMoto, design, updates
        |                              |
        +---- signed packages ---------+
                       |
              Central registry (versions pinned)
                       |
        ISO build pipeline (CI, reproducible)
          base system + shell + centre + modules
          + branded installer (Calamares)
                       |
        Signed ISO + SHA-256 checksum published
          x86_64 and arm64, same Mewlith version
```

1. **Pin versions.** The ISO build reads the registry and pins
   exact module versions. Same input, same ISO, every time.
2. **Assemble.** Base system (Ubuntu 26.04 LTS), KDE Plasma 6
   shell with Mew Combined layout and Midnight Line icons,
   Mewlith Centre, and the modules. Nothing else changes.
3. **Installer inside.** Calamares with our steps: Welcome
   (large text, AutoMoto voice), Layout and look, Disk (alongside
   Windows recommended / erase / manual), Encryption, You and
   AutoMoto, Install with progress out of 100.
4. **Sign and checksum.** ISO signed with the Mewlith release
   key; SHA-256 published beside it. The USB writer verifies
   both before writing. Production key custody is Yasin's call.
5. **Prove before release.** CI boots the ISO in a VM, installs
   to a virtual disk, first-boot health check exact counts,
   module update alone, rollback. No pass, no release.

## How a user installs it

1. Download the ISO for their device + the MewOS USB writer
   (Windows, macOS, Linux versions).
2. Writer verifies signature and checksum, writes USB stick.
3. Boot from USB, try MewOS live first, or install.
4. Installer guides in plain English, large text, voice option.
5. First boot: health check exact counts, rollback snapshot,
   Update Centre brings every module to the latest approved
   version from the registry.

Offline install works from the ISO alone. Online install gets
the newest module versions during setup.

## Updates after install

The ISO is only the delivery van. After install, the central
registry updates each module alone, same version same day on
MewOS, Windows, macOS and Linux. A new ISO is only needed for
new installs and major base-system jumps.

## Levels, in order

- **v0 (now):** Ubuntu 26.04 LTS with KDE Plasma 6 in a VM +
  centre and modules installed from the registry by script.
  Proves shell, centre, update-alone, rollback.
- **v0.5:** reproducible ISO build in CI + branded installer.
  Installable file for x86_64 PCs and VMs.
- **v1:** arm64 ISO added; evaluate atomic base for rollback of
  the whole system. Only base/installer change; centre, modules
  and user data carry over.

## Proof gates before anyone is told to install

1. ISO boots in VM; install to empty virtual disk; screenshot.
2. Dual-boot beside Windows in VM; both still boot.
3. Encrypted install, reboot, unlock, recovery key works.
4. Offline install completes; online gets newest modules.
5. Secure Boot on; boots without BIOS changes.
6. First-boot health check exact counts; rollback proven.
7. One module updates alone, others untouched, versions checked.
8. Real hardware only with Yasin's explicit say-so.
