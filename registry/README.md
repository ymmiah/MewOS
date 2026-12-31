# Mewlith module registry prototype

This is the central place every system reads for module updates.
GitHub holds the code. Users do not install from GitHub directly.
Tested, signed module packages are listed here, and MewOS,
Windows, macOS and Linux all read the same signed index. That is
how the same module version can be offered everywhere at the
same time.

## What is here

- `index.json` — the signed list of module packages.
- `index.json.sig` — its Ed25519 signature.
- `packages/` — prototype package files named by the index.
- `keys/` — prototype-only signing keys. Read `keys/README.md`.
- `tools/build_index.py` — builds and signs the index from module
  manifests and package files.
- `tools/verify_index.py` — checks the signature.
- `tools/update_check.py` — compares installed versions with the
  index and reports exact updates, refusals and current modules.
- `examples/installed-preview.json` — an example installed state.
- `tests/` — exact-count tests for build, signing, tampering,
  update detection, centre refusal, channels and rollback.

Each index entry carries the module, version, channel, package
name, real SHA-256, size, Mewlith Centre version needed, rollback
version, systems, entry point, health check, licence and repo.

## How an update reaches every system

1. A module change is pushed to its GitHub repo and tested.
2. A version tag is Yasin's call. No tag means no release.
3. Packages are built for MewOS, Windows, macOS and Linux.
4. The registry index is rebuilt and signed, Preview first.
5. Each system's Update Centre verifies the signature, checks
   the centre version and channel, then offers only that module.
6. After install, the module health check runs. Failure means
   rollback of that module only.

Stable systems never see Preview entries. Preview systems see
Preview and Stable. A module needing a newer Mewlith Centre is
refused in plain words, never installed anyway.

## Try the prototype

```bash
cd ~/workspace/mewos/registry
python3 tools/verify_index.py --public-key keys/prototype-public.pem
python3 tools/update_check.py \
  --public-key keys/prototype-public.pem \
  --installed examples/installed-preview.json
```

## Honest limits

- This is a static signed index on disk. It is not hosted yet.
- The signing key is prototype-only. Production key custody is
  Yasin's decision.
- The seeded Mew Media Player 0.1.0 package is a source archive
  on the Preview channel. It is not a tagged release, not an
  installer, and not proof of packaged smoke tests.
- Hosting, download mirrors, bad-version marking, staged rollout
  and the MewOS Update Centre itself are later steps.
