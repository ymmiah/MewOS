# How GitHub, MewOS and every system update together

30 December 2026. Example module: Mew Media Player
(public repo ymmiah/MewMedia). The same link works for every
module: Shell, Icons, AutoMoto Core, Documents, Developer,
MewPaw, App Router, Media, Files/Settings, Base System.

## The one rule

GitHub is where code lives. It is never what users install from
directly. Between GitHub and the user sits our central registry:
tested, signed, versioned module packages. MewOS, Windows, macOS
and Linux all read the same registry, so they update together.

## The flow

```
1. Code change
   Developer pushes to the module repo (e.g. ymmiah/MewMedia)
        |
2. Automatic tests (GitHub Actions)
   Ubuntu + Windows + macOS, exact pass/fail counts
   Any failure stops the release. Queued is not green.
        |
3. Version tag (Yasin's call)
   e.g. MewMedia v0.2.0. No tag, no release.
        |
4. Package build
   CI builds one signed package per system from the same tag:
   MewOS module package, Windows installer, macOS app, Linux package
   Each with checksum and signature.
        |
5. Central registry
   Packages publish to the Mewlith module registry with a manifest:
   module id, version, centre version needed, changelog, rollback
   version, channel (Preview first, then Stable).
        |
6. Same-time update everywhere
   MewOS Update Centre, Mewlith on Windows, macOS and Linux all
   see the same module version on the same day and offer it.
   Only that module updates. Nothing else is touched.
        |
7. Health check and rollback
   After install, the module health check runs with exact counts.
   Fail means automatic rollback of that module only, and the
   registry marks that version bad so no other machine takes it.
```

## How MewOS links to it

- MewOS ships with the **Update Engine** and the **module
  registry address** built in. That is the whole link.
- The ISO carries the module versions current at build time for
  offline install. After first boot, the Update Centre checks the
  registry and brings every module to the latest approved version.
- Each module declares which Mewlith Centre version it needs.
  Incompatible combinations are refused plainly, never installed.
- User choice stays: automatic, ask first, or manual; Stable or
  Preview channel; rollback any module from the Update Centre.
- No account, no telemetry. The registry serves signed packages;
  the signature is checked on the device before install.

## Why not a submodule or copying code into the OS repo

| Link method | Problem |
|---|---|
| Copy module code into MewOS repo | Two copies drift; a fix must be made twice |
| Git submodule | OS build breaks when a module moves; updates need OS rebuild |
| **Signed module package + registry (chosen)** | One source repo per module, one version everywhere, OS never rebuilds for a module update |

## Release train, same version everywhere

- Mewlith Core releases carry one version number across MewOS,
  Windows, macOS and Linux, shown as e.g. "MewOS 1.0 with
  Mewlith 5.8.0".
- Module releases are independent but use the same pipeline, so a
  Media update and a Core update can ship the same day without
  blocking each other.
- A release is only called released when every system in the
  train passes its packaged smoke test, exact counts shown.

## What we do next, in order

1. **Finish MewMedia CI proof:** macOS job was queued; confirm it
   passes, exact counts, before any release claim.
2. **Module manifest:** add `module.json` to MewMedia (id, version,
   centre version needed, entry point, health-check command) so
   the registry and MewOS can read it. Same manifest shape for
   every module, centralised.
3. **Package build in CI:** on version tag, build the signed
   module package plus Windows/macOS/Linux packages, checksums
   published with the GitHub Release. Tag and release stay
   Yasin's call.
4. **Registry prototype:** a signed index file listing modules,
   versions, channels and package links. Start simple (static
   signed index), grow only when it breaks.
5. **MewOS v0 in a VM:** Ubuntu 26.04 + KDE, install the centre
   and the Media module from the registry prototype, prove:
   install, update Media alone, rollback, exact counts,
   screenshot. This proves the whole link end to end.
6. **Then the ISO:** reproducible build carrying centre + modules
   at registry versions, branded installer, offline install,
   first-boot update to latest.
7. **Repeat per module:** Documents, Developer, MewPaw, App
   Router each get the same manifest, pipeline and registry entry.
   New features arrive as new modules the same way.
