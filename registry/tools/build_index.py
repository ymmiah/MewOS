#!/usr/bin/env python3
"""Build and sign the Mewlith module registry index."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from registry_common import RegistryError, parse_version, sha256_file, sign_index, validate_manifest


def build_entry(
    manifest_path: Path,
    package_path: Path,
    channel: str,
    rollback_version: str | None,
    package_url: str | None = None,
) -> dict[str, Any]:
    manifest = validate_manifest(json.loads(manifest_path.read_text(encoding="utf-8")))
    if channel not in manifest["channels"]:
        raise RegistryError(
            f"Channel {channel!r} is not declared by module {manifest['id']}."
        )
    if rollback_version is not None:
        parse_version(rollback_version)
        if parse_version(rollback_version) >= parse_version(manifest["version"]):
            raise RegistryError("Rollback version must be older than the package version.")
    if not package_path.is_file():
        raise RegistryError(f"Package file not found: {package_path}")
    return {
        "module": manifest["id"],
        "name": manifest["name"],
        "version": manifest["version"],
        "channel": channel,
        "package": package_url or f"packages/{package_path.name}",
        "sha256": sha256_file(package_path),
        "size_bytes": package_path.stat().st_size,
        "centre_version_needed": manifest["centre_version_needed"],
        "rollback_version": rollback_version,
        "systems": manifest["systems"],
        "entry_point": manifest["entry_point"],
        "health_check": manifest["health_check"],
        "licence": manifest["licence"],
        "repo": manifest["repo"],
    }


def build_index(entries: list[dict[str, Any]], generated_for: str = "prototype") -> dict[str, Any]:
    seen: set[tuple[str, str, str]] = set()
    for entry in entries:
        key = (entry["module"], entry["version"], entry["channel"])
        if key in seen:
            raise RegistryError(f"Duplicate registry entry: {key}")
        seen.add(key)
    return {
        "schema_version": 1,
        "registry": "Mewlith module registry",
        "generated_for": generated_for,
        "entries": sorted(entries, key=lambda e: (e["module"], e["channel"], parse_version(e["version"]))),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and sign index.json.")
    parser.add_argument(
        "--entry", action="append", required=True,
        help="manifest_path:package_path:channel[:rollback_version]",
    )
    parser.add_argument("--out", default="index.json")
    parser.add_argument("--signature-out", default="index.json.sig")
    parser.add_argument("--private-key", required=True)
    args = parser.parse_args()

    entries = []
    for spec in args.entry:
        parts = spec.split(":")
        if len(parts) not in (3, 4):
            parser.error("--entry must be manifest:package:channel[:rollback_version]")
        manifest, package, channel = parts[:3]
        rollback = parts[3] if len(parts) == 4 and parts[3] else None
        entries.append(build_entry(Path(manifest), Path(package), channel, rollback))

    index = build_index(entries)
    Path(args.out).write_text(json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    signature = sign_index(index, Path(args.private_key))
    Path(args.signature_out).write_text(
        json.dumps(signature, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"Wrote {args.out} with {len(entries)} entr{'y' if len(entries)==1 else 'ies'} and {args.signature_out}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
