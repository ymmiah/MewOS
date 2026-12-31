# How GitHub plugs in and updates reach every device

30 December 2026. Especially security updates.

## The plug: GitHub is the source, registry is the delivery

Every module lives in its own GitHub repo (Media is
ymmiah/MewMedia today; Documents, Developer, MewPaw, Backup,
Shell, Icons, AutoMoto Core, Base System follow the same shape).
Each repo carries the central `module.json` manifest.

```
GitHub repo (code)
  push / pull request
    -> CI tests: Ubuntu + Windows + macOS, exact counts
    -> security scans: dependency audit, secret scan, static analysis
  version tag (Yasin's call)
    -> CI builds packages for MewOS, Windows, macOS, Linux
    -> packages signed, checksums made
    -> publish to central registry (Preview, then Stable)
  devices check registry
    -> Update Centre offers same version, same day, everywhere
    -> install that module alone, health check, rollback if fail
```

Users never install from GitHub. GitHub can be down, renamed or
rate-limited and installed devices still update from the
registry. The registry index is signed; devices verify the
signature before offering anything, and verify each package
checksum before installing.

## Normal feature update

1. Build the feature on a branch, pull request, CI green.
2. Merge is Yasin's call. Tag the version when ready.
3. Packages publish to **Preview** first. Preview users and our
   own VM get it; health counts watched.
4. Promote to **Stable**. Every device offers it the same day.
5. User choice: automatic, ask first, or manual. No forced
   restart during work. Rollback any module from Update Centre.

## Security update fast lane

When a security hole is found — ours, or in a library we ship:

1. **Fix first, announce after.** Patch on a private branch,
   minimal change, no feature work mixed in.
2. **Same tests, faster lane.** Full CI still runs; nothing is
   skipped. A security fix that breaks the module helps nobody.
3. **Severity decides speed:**
   - Critical (remote code, data leak): Stable immediately
     after CI + VM smoke, staged over hours, not days.
   - High: Preview for a short soak, then Stable same day.
   - Medium/low: next normal release.
4. **Signed and marked.** Registry entry carries severity and a
   plain-English note: what was wrong, what changed, whether
   user action is needed. No scare words, no hiding.
5. **Devices act by user setting, with one exception:** if the
   user chose automatic, security updates install automatically
   and report after. If ask-first, the prompt says plainly
   "Security update" with the reason. Manual users still get a
   clear notice; silence is not an option for critical fixes.
6. **Bad version kill switch.** If a shipped version proves
   harmful, the registry marks it bad: devices stop taking it,
   affected devices roll that module back, fixed version follows
   the fast lane.
7. **Base system security** (kernel, drivers, browser engine)
   ships the same way as a Base System module update, with
   snapshot before, rollback after if health check fails.

## Who can push what

- Code: branch + pull request, CI green, merge is Yasin's call.
- Release tag: Yasin's call, every time. No tag, no packages.
- Signing key: production key custody is Yasin's decision;
  prototype key never signs a public release.
- Registry publish: only CI from a tagged, green build. No
  hand-uploaded packages, ever.
- Emergency security tag: still Yasin's call, with the severity
  note and test counts in front of him before he taps.

## What the user sees

Update Centre, large text, plain English:

> **Security update — MewPaw Browser 0.3.1**
> Fixes a hole that could let a website read files it should
> not. Restart of the browser only. [Update now] [Tonight]

After: exact counts — installed, health check 7/7, or rolled
back with the reason. Activity log entry with undo where safe.

## Proof gates

1. Push a test fix, watch CI exact counts on three systems.
2. Tag, packages built and signed, registry Preview entry.
3. VM device offers it, installs module alone, health counts.
4. Mark version bad in a test registry; device refuses it.
5. Rollback proven; user settings and files untouched.
6. Tampered package and tampered index refused, plainly.
