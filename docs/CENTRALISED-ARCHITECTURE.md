# MewOS — Centralised Architecture

Approved direction, 30 December 2026: **everything centralised**.
Update one section without touching the whole operating system.
Future features arrive the same way.

## The rule

One centre, many modules.

- The centre owns the shared things every part needs.
- Each section is its own module with its own version.
- Updating a module updates only that module.
- A new feature is a new module, or a module update.
- Nothing needs a whole-OS rebuild for a section change.

## Central services (shared by everything)

| Central service | Owns |
|---|---|
| Central Design System | Themes, icon packs, dock styles, layouts, tokens. Change once, changes everywhere. |
| Mewlith Core (AutoMoto) | Assistant, memory, skills, voice, model routing, approvals. Same core on MewOS, Windows, macOS, Linux. |
| Update Engine | Signed module updates, channels, staged rollout, per-module rollback. |
| Permissions and Identity | Mic, screen, folders, approvals, plain-English activity log with undo. |
| Storage and Files Service | Files, search, backup, export/delete memory. |
| Notifications | Alerts, approval cards, progress out of 100. |
| App Router | Double-click routing: native first, Windows route, Mac route (Preview), Android route. |

## Modules (each updates alone)

| Module | Example future update | Touches |
|---|---|---|
| Shell and Dock | New dock style | Shell only |
| Icons and Themes | New icon pack, e.g. Gold Line | Icons only |
| AutoMoto Core | New skill, better voice | Core only, same day on every system |
| Document Studio | New chart type | Documents only |
| Developer Studio | New build target | Developer only |
| MewPaw Browser | New shield rule set | Browser only |
| App Router | Better Windows/Mac compatibility | Router only |
| Video and Music | New codec, new subtitle feature | Media only |
| Files and Settings | New setting, new view | Files/Settings only |
| Base System | Kernel/driver/security image | Atomic image, rollback, rare |

## How a module update works

1. Update Centre shows the module, its version, size and what changed.
2. User approves, or auto-update if they chose it.
3. Signed package downloads. Signature checked before install.
4. Module swaps in place. Other modules keep running untouched.
5. Health check runs. Exact pass/fail counts shown.
6. Fail means automatic rollback of that module only.
7. Activity log records it in plain English, with undo.

No restart for module updates. Base-system updates are atomic
with rollback and never force a restart during work.

## Compatibility and safety

- Every module declares which central-service versions it needs.
- The Update Engine refuses an incompatible combination plainly,
  instead of breaking the system.
- Feature flags let a new feature roll out slowly and switch off
  instantly without removing the module.
- Channels: Stable and Preview, chosen by the user.
- Same Mewlith Core version ships the same day to MewOS, Windows,
  macOS and Linux. Shown as e.g. "MewOS 1.0 with Mewlith 5.8.0".
- Claim only proven: a module is "updated" only after its packaged
  health check passes, with exact counts.

## Customisation is central too

Icon pack (Midnight Line in use; Violet Glass and Mono Paw kept as
options), icon shape, accent, size, dock style, layout
(Combined default; Windows-like and Mac-like options), theme
(Midnight, Cloud, Violet), labels, large icons and auto-hide all
live in the Central Design System. One choice applies to dock,
launcher, files, settings and every app at once. AutoMoto can draw
a new icon pack in the same Mew line style; the user approves it;
it becomes a new option in the same central place.

## Prototype proof in this workspace

- `central/tokens.css` — the single source of truth for design.
- `central/modules.json` — the module registry.
- Every prototype screen links the central tokens (verified 6/6
  main screens). Changing the central file changes every screen.
- `icon_system.py` — the bespoke Mew line-icon set.

This is the design contract for the v0 build: central first,
modules around it, updates per section.
