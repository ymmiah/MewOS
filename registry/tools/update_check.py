#!/usr/bin/env python3
"""Check installed module versions against the signed registry index."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from registry_common import RegistryError, centre_satisfies, parse_version, verify_index


def check_updates(index: dict[str, Any], installed: dict[str, Any]) -> dict[str, Any]:
    centre_version = installed.get("centre_version")
    channel = installed.get("channel", "stable")
    modules = installed.get("modules", {})
    if channel not in {"preview", "stable"}:
        raise RegistryError("Installed channel must be preview or stable.")
    parse_version(centre_version)
    if not isinstance(modules, dict):
        raise RegistryError("Installed modules must be an object of module: version.")

    visible_channels = {"stable"} if channel == "stable" else {"preview", "stable"}
    updates: list[dict[str, Any]] = []
    refused: list[dict[str, Any]] = []
    current: list[str] = []

    by_module: dict[str, list[dict[str, Any]]] = {}
    for entry in index.get("entries", []):
        if entry["channel"] in visible_channels:
            by_module.setdefault(entry["module"], []).append(entry)

    for module, installed_version in sorted(modules.items()):
        installed_tuple = parse_version(installed_version)
        candidates = [
            e for e in by_module.get(module, [])
            if parse_version(e["version"]) > installed_tuple
        ]
        if not candidates:
            current.append(module)
            continue
        newest = max(candidates, key=lambda e: parse_version(e["version"]))
        if not centre_satisfies(centre_version, newest["centre_version_needed"]):
            refused.append({
                "module": module,
                "installed_version": installed_version,
                "available_version": newest["version"],
                "reason": (
                    f"Needs Mewlith Centre {newest['centre_version_needed']}; "
                    f"this system has {centre_version}. Update refused."
                ),
            })
            continue
        updates.append({
            "module": module,
            "name": newest["name"],
            "installed_version": installed_version,
            "available_version": newest["version"],
            "channel": newest["channel"],
            "package": newest["package"],
            "sha256": newest["sha256"],
            "size_bytes": newest["size_bytes"],
            "rollback_version": newest["rollback_version"],
        })

    return {
        "centre_version": centre_version,
        "channel": channel,
        "updates_available": updates,
        "refused": refused,
        "already_current": current,
        "counts": {
            "updates": len(updates),
            "refused": len(refused),
            "already_current": len(current),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check for module updates.")
    parser.add_argument("--index", default="index.json")
    parser.add_argument("--signature", default="index.json.sig")
    parser.add_argument("--public-key", required=True)
    parser.add_argument("--installed", required=True)
    args = parser.parse_args()

    index = json.loads(Path(args.index).read_text(encoding="utf-8"))
    signature = json.loads(Path(args.signature).read_text(encoding="utf-8"))
    if not verify_index(index, signature, Path(args.public_key)):
        print(json.dumps({"ok": False, "reason": "Registry signature check failed. Nothing was offered."}, indent=2))
        return 2
    installed = json.loads(Path(args.installed).read_text(encoding="utf-8"))
    print(json.dumps({"ok": True, **check_updates(index, installed)}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
