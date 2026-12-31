"""Shared helpers for the Mewlith module registry prototype.

Own code, Python standard library only.  Signing uses the system
OpenSSL command for real Ed25519 signatures because the Python
``cryptography`` package is not installed in this environment.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
CONSTRAINT_RE = re.compile(r"^(>=|<=|>|<|==)(\d+\.\d+\.\d+)$")
CHANNELS = {"preview", "stable"}


class RegistryError(ValueError):
    pass


def canonical_json(data: Any) -> bytes:
    """Stable bytes for signing: sorted keys, compact separators."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_version(version: str) -> tuple[int, int, int]:
    if not isinstance(version, str) or not VERSION_RE.fullmatch(version):
        raise RegistryError(f"Version must look like 1.2.3: {version!r}")
    major, minor, patch = version.split(".")
    return int(major), int(minor), int(patch)


def centre_satisfies(centre_version: str, requirement: str) -> bool:
    centre = parse_version(centre_version)
    for raw in requirement.split(","):
        match = CONSTRAINT_RE.fullmatch(raw.strip())
        if not match:
            raise RegistryError(f"Bad centre requirement: {requirement!r}")
        operator, wanted_text = match.groups()
        wanted = parse_version(wanted_text)
        ok = {
            ">=": centre >= wanted,
            "<=": centre <= wanted,
            ">": centre > wanted,
            "<": centre < wanted,
            "==": centre == wanted,
        }[operator]
        if not ok:
            return False
    return True


def validate_manifest(manifest: Any) -> dict[str, Any]:
    required = {
        "schema_version", "id", "name", "version", "centre_version_needed",
        "entry_point", "health_check", "channels", "systems", "licence", "repo",
    }
    if not isinstance(manifest, dict):
        raise RegistryError("Manifest must be a JSON object.")
    missing = sorted(required - manifest.keys())
    if missing:
        raise RegistryError(f"Manifest is missing: {', '.join(missing)}")
    if manifest["schema_version"] != 1:
        raise RegistryError("Only manifest schema_version 1 is supported.")
    parse_version(manifest["version"])
    # Reuse the constraint parser as validation.
    centre_satisfies("0.0.0", manifest["centre_version_needed"])
    if not set(manifest["channels"]).issubset(CHANNELS) or not manifest["channels"]:
        raise RegistryError("Manifest channels must include preview and/or stable.")
    return manifest


def _openssl(args: list[str], data: bytes) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["openssl", *args], input=data, capture_output=True, check=False)


def generate_keypair(private_key: Path, public_key: Path) -> None:
    private_key.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(private_key)],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise RegistryError(f"OpenSSL could not create a key: {result.stderr.strip()}")
    result = subprocess.run(
        ["openssl", "pkey", "-in", str(private_key), "-pubout", "-out", str(public_key)],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise RegistryError(f"OpenSSL could not export the public key: {result.stderr.strip()}")
    private_key.chmod(0o600)


def sign_index(index: dict[str, Any], private_key: Path) -> dict[str, Any]:
    # OpenSSL one-shot Ed25519 needs a real input file to size it.
    data_path = private_key.with_suffix(".sign-tmp")
    try:
        data_path.write_bytes(canonical_json(index))
        result = _openssl(
            ["pkeyutl", "-sign", "-inkey", str(private_key), "-rawin", "-in", str(data_path)],
            b"",
        )
    finally:
        data_path.unlink(missing_ok=True)
    if result.returncode:
        raise RegistryError(
            "OpenSSL could not sign the index: " + result.stderr.decode(errors="replace").strip()
        )
    return {
        "algorithm": "Ed25519",
        "signed": "canonical index.json",
        "signature_base64": base64.b64encode(result.stdout).decode(),
    }


def verify_index(index: dict[str, Any], signature: dict[str, Any], public_key: Path) -> bool:
    if signature.get("algorithm") != "Ed25519":
        return False
    try:
        raw = base64.b64decode(signature["signature_base64"], validate=True)
    except Exception:
        return False
    # OpenSSL reads the signature from a file, so use a temporary file
    # beside the public key and remove it immediately.
    sig_path = public_key.with_suffix(".verify-tmp")
    data_path = public_key.with_suffix(".data-tmp")
    try:
        sig_path.write_bytes(raw)
        data_path.write_bytes(canonical_json(index))
        result = _openssl(
            ["pkeyutl", "-verify", "-pubin", "-inkey", str(public_key),
             "-rawin", "-sigfile", str(sig_path), "-in", str(data_path)],
            b"",
        )
        return result.returncode == 0
    finally:
        sig_path.unlink(missing_ok=True)
        data_path.unlink(missing_ok=True)
