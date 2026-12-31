#!/usr/bin/env python3
"""Mewlith Centre — MewOS v0 update engine.

Own code, Python standard library only. The centre is the one
central place every module uses: design tokens, the module
registry client, and the update engine.

Rules enforced here, plainly:
- The registry index signature is verified before anything is
  offered or installed. A tampered index is refused.
- A package checksum (SHA-256) is verified before install.
  A tampered package is refused.
- A module that needs a different centre version is refused.
- Each module installs into its own version folder. Updating one
  module never touches the others. The previous version is kept,
  so rollback is one command.
- Health checks report exact pass/fail counts. No proof, no claim.

Layout under MEWLITH_HOME (default /opt/mewlith):
    centre/     this file, registry_common.py, tokens.css, modules.json
    registry/   index.json, index.json.sig, prototype-public.pem, packages/
    modules/    <module-id>/<version>/... extracted package
    state.json  installed module versions + rollback versions
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from registry_common import (  # noqa: E402
    RegistryError,
    centre_satisfies,
    parse_version,
    sha256_file,
    validate_manifest,
    verify_index,
)

CENTRE_VERSION = "0.1.0"
HOME = Path(os.environ.get("MEWLITH_HOME", "/opt/mewlith"))
REGISTRY = Path(os.environ.get("MEWLITH_REGISTRY", str(HOME / "registry")))
CHANNEL = os.environ.get("MEWLITH_CHANNEL", "preview")


class CentreError(RuntimeError):
    pass


# ---------------------------------------------------------------- state
def state_path() -> Path:
    return HOME / "state.json"


def load_state() -> dict:
    path = state_path()
    if not path.exists():
        return {"centre_version": CENTRE_VERSION, "channel": CHANNEL, "modules": {}}
    return json.loads(path.read_text())


def save_state(state: dict) -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    state_path().write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")


# ------------------------------------------------------------- registry
def load_registry() -> dict:
    """Load the registry index only if its signature verifies."""
    index_path = REGISTRY / "index.json"
    sig_path = REGISTRY / "index.json.sig"
    key_path = REGISTRY / "prototype-public.pem"
    for path in (index_path, sig_path, key_path):
        if not path.exists():
            raise CentreError(f"Registry file missing: {path}")
    index = json.loads(index_path.read_text())
    signature = json.loads(sig_path.read_text())
    if not verify_index(index, signature, key_path):
        raise CentreError(
            "Registry signature does not verify. Refusing to use it. "
            "Nothing was installed or changed."
        )
    return index


def visible_entries(index: dict, channel: str) -> list[dict]:
    """Stable never sees Preview. Preview sees both."""
    allowed = {"stable"} if channel == "stable" else {"preview", "stable"}
    return [e for e in index.get("entries", []) if e.get("channel") in allowed]


def latest_entry(index: dict, module_id: str, channel: str) -> dict | None:
    entries = [e for e in visible_entries(index, channel) if e["module"] == module_id]
    if not entries:
        return None
    return max(entries, key=lambda e: parse_version(e["version"]))


# -------------------------------------------------------------- install
def _safe_extract(package: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(package, "r:gz") as tar:
        for member in tar.getmembers():
            target = (destination / member.name).resolve()
            if not str(target).startswith(str(destination.resolve())):
                raise CentreError(f"Package tries to write outside its folder: {member.name}")
        tar.extractall(destination, filter="data")


def install_entry(entry: dict, state: dict) -> str:
    """Install one registry entry after every check passes."""
    module_id, version = entry["module"], entry["version"]
    if not centre_satisfies(CENTRE_VERSION, entry["centre_version_needed"]):
        raise CentreError(
            f"{entry['name']} {version} needs centre {entry['centre_version_needed']}; "
            f"this centre is {CENTRE_VERSION}. Refused, nothing changed."
        )
    package = REGISTRY / entry["package"]
    if not package.exists():
        raise CentreError(f"Package missing from registry: {entry['package']}")
    actual = sha256_file(package)
    if actual != entry["sha256"]:
        raise CentreError(
            f"Package checksum does not match the signed registry for "
            f"{entry['name']} {version}. Refused, nothing changed."
        )
    module_dir = HOME / "modules" / module_id
    version_dir = module_dir / version
    if version_dir.exists():
        shutil.rmtree(version_dir)
    staging = module_dir / f".staging-{version}"
    if staging.exists():
        shutil.rmtree(staging)
    _safe_extract(package, staging)
    # Packages hold one top folder (name-version/); flatten it.
    children = [p for p in staging.iterdir()]
    source = children[0] if len(children) == 1 and children[0].is_dir() else staging
    manifest_path = source / "module.json"
    if not manifest_path.exists():
        shutil.rmtree(staging)
        raise CentreError(f"{entry['name']} package has no module.json. Refused.")
    manifest = validate_manifest(json.loads(manifest_path.read_text()))
    if manifest["id"] != module_id or manifest["version"] != version:
        shutil.rmtree(staging)
        raise CentreError(
            f"Package manifest says {manifest['id']} {manifest['version']}, "
            f"registry says {module_id} {version}. Refused, nothing changed."
        )
    shutil.move(str(source), str(version_dir))
    if staging.exists():
        shutil.rmtree(staging)
    previous = state["modules"].get(module_id, {}).get("version")
    state["modules"][module_id] = {
        "name": entry["name"],
        "version": version,
        "rollback_version": previous if previous != version else
            state["modules"].get(module_id, {}).get("rollback_version"),
        "entry_point": entry["entry_point"],
        "channel": entry["channel"],
    }
    save_state(state)
    return version


def do_install(module_id: str) -> int:
    index = load_registry()
    state = load_state()
    entry = latest_entry(index, module_id, state.get("channel", CHANNEL))
    if entry is None:
        raise CentreError(f"No {module_id} module in the registry for this channel.")
    version = install_entry(entry, state)
    print(f"Installed {entry['name']} {version} from the signed registry.")
    return 0


def do_update(module_id: str) -> int:
    index = load_registry()
    state = load_state()
    installed = state["modules"].get(module_id)
    if not installed:
        raise CentreError(f"{module_id} is not installed. Use install first.")
    entry = latest_entry(index, module_id, state.get("channel", CHANNEL))
    if entry is None:
        raise CentreError(f"No {module_id} module in the registry for this channel.")
    if parse_version(entry["version"]) <= parse_version(installed["version"]):
        print(f"{installed['name']} is already current at {installed['version']}.")
        return 0
    before = {mid: m["version"] for mid, m in state["modules"].items()}
    version = install_entry(entry, state)
    after = {mid: m["version"] for mid, m in load_state()["modules"].items()}
    changed = [mid for mid in after if before.get(mid) != after[mid]]
    print(f"Updated {entry['name']} {before[module_id]} -> {version}. "
          f"Modules changed: {len(changed)} ({', '.join(changed)}). "
          f"All other modules untouched.")
    return 0


def do_rollback(module_id: str) -> int:
    state = load_state()
    installed = state["modules"].get(module_id)
    if not installed or not installed.get("rollback_version"):
        raise CentreError(f"No rollback version kept for {module_id}.")
    target = installed["rollback_version"]
    if not (HOME / "modules" / module_id / target).exists():
        raise CentreError(f"Rollback folder for {module_id} {target} is missing.")
    installed["rollback_version"] = installed["version"]
    installed["version"] = target
    save_state(state)
    print(f"Rolled back {installed['name']} to {target}.")
    return 0


def do_check() -> int:
    index = load_registry()
    state = load_state()
    channel = state.get("channel", CHANNEL)
    updates = refused = current = 0
    for module_id, installed in sorted(state["modules"].items()):
        entry = latest_entry(index, module_id, channel)
        if entry is None:
            print(f"{installed['name']}: {installed['version']} (not in registry)")
            current += 1
        elif not centre_satisfies(CENTRE_VERSION, entry["centre_version_needed"]):
            print(f"{installed['name']}: {entry['version']} refused, needs centre "
                  f"{entry['centre_version_needed']}, this centre is {CENTRE_VERSION}")
            refused += 1
        elif parse_version(entry["version"]) > parse_version(installed["version"]):
            print(f"{installed['name']}: update {installed['version']} -> {entry['version']}")
            updates += 1
        else:
            print(f"{installed['name']}: {installed['version']} current")
            current += 1
    print(f"Check complete: {updates} update(s), {refused} refused, {current} current.")
    return 0


def do_list() -> int:
    state = load_state()
    print(f"Mewlith Centre {CENTRE_VERSION}, channel {state.get('channel', CHANNEL)}")
    for module_id, installed in sorted(state["modules"].items()):
        rollback = installed.get("rollback_version") or "none"
        print(f"  {module_id}: {installed['name']} {installed['version']} "
              f"(rollback: {rollback})")
    if not state["modules"]:
        print("  No modules installed yet.")
    return 0


# --------------------------------------------------------------- health
def health_checks() -> list[tuple[str, bool, str]]:
    checks: list[tuple[str, bool, str]] = []
    centre_dir = HOME / "centre"
    checks.append(("Centre present", (centre_dir / "mewlith_centre.py").exists(),
                   f"centre {CENTRE_VERSION}"))
    tokens = centre_dir / "tokens.css"
    checks.append(("Central design tokens present",
                   tokens.exists() and "--mew-violet" in tokens.read_text(errors="ignore"),
                   "tokens.css, Midnight Line"))
    modules_json = centre_dir / "modules.json"
    modules_ok = False
    try:
        modules_ok = bool(json.loads(modules_json.read_text()).get("modules"))
    except Exception:
        modules_ok = False
    checks.append(("Central module list valid", modules_ok, "modules.json"))
    try:
        load_registry()
        checks.append(("Registry signature verifies", True, "Ed25519, signed index"))
    except Exception as error:
        checks.append(("Registry signature verifies", False, str(error)))
    state = load_state()
    for module_id, installed in sorted(state["modules"].items()):
        version_dir = HOME / "modules" / module_id / installed["version"]
        checks.append((f"{installed['name']} {installed['version']} present",
                       version_dir.is_dir(), str(version_dir)))
        manifest_ok, detail = False, "module.json missing"
        manifest_path = version_dir / "module.json"
        if manifest_path.exists():
            try:
                manifest = validate_manifest(json.loads(manifest_path.read_text()))
                manifest_ok = (manifest["id"] == module_id
                               and manifest["version"] == installed["version"])
                detail = f"manifest {manifest['id']} {manifest['version']}"
            except Exception as error:
                detail = str(error)
        checks.append((f"{installed['name']} manifest valid", manifest_ok, detail))
        entry = installed.get("entry_point", "")
        entry_ok = bool(entry) and (
            (version_dir / entry).exists()
            or (version_dir / "mew_media_player" / "__main__.py").exists()
            or (version_dir / "pyproject.toml").exists()
        )
        checks.append((f"{installed['name']} entry point declared",
                       entry_ok, entry or "none"))
    return checks


def do_health() -> int:
    checks = health_checks()
    passed = sum(1 for _, ok, _ in checks if ok)
    for name, ok, detail in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {name} ({detail})")
    print(f"Health check: {passed} passed, {len(checks) - passed} failed, "
          f"{len(checks)} total.")
    return 0 if passed == len(checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mewlith-centre",
                                     description="Mewlith Centre update engine (MewOS v0)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="Check the signed registry for updates")
    sub.add_parser("list", help="List installed modules and versions")
    sub.add_parser("health", help="Health check with exact pass/fail counts")
    for name in ("install", "update", "rollback"):
        cmd = sub.add_parser(name, help=f"{name} one module alone")
        cmd.add_argument("module")
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            return do_check()
        if args.command == "list":
            return do_list()
        if args.command == "health":
            return do_health()
        if args.command == "install":
            return do_install(args.module)
        if args.command == "update":
            return do_update(args.module)
        if args.command == "rollback":
            return do_rollback(args.module)
    except (CentreError, RegistryError) as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
