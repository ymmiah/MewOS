"""Tests for the Mewlith Centre update engine (MewOS v0).

Own code. Builds a real signed test registry in a temp folder:
real Ed25519 signature, real SHA-256 checksums, real tar packages.
"""

from __future__ import annotations

import importlib
import io
import json
import os
import sys
import tarfile
from pathlib import Path

import pytest

CENTRE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CENTRE_DIR))
import registry_common as rc  # noqa: E402


def make_package(registry: Path, module_id: str, name: str, version: str,
                 centre_needed: str = ">=0.1.0,<1.0.0") -> dict:
    manifest = {
        "schema_version": 1, "id": module_id, "name": name, "version": version,
        "centre_version_needed": centre_needed, "entry_point": f"{module_id}-app",
        "health_check": ["python", "-m", "manifest", "--health-check"],
        "channels": ["preview", "stable"], "systems": ["mewos"],
        "licence": "AGPL-3.0-only", "repo": "https://example.invalid/repo",
    }
    top = f"{module_id}-{version}"
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for filename, text in ((f"{top}/module.json", json.dumps(manifest)),
                               (f"{top}/pyproject.toml", "[project]\n")):
            data = text.encode()
            info = tarfile.TarInfo(filename)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    package_rel = f"packages/{module_id}-{version}.tar.gz"
    package_path = registry / package_rel
    package_path.parent.mkdir(parents=True, exist_ok=True)
    package_path.write_bytes(buffer.getvalue())
    return {
        "module": module_id, "name": name, "version": version, "channel": "preview",
        "package": package_rel, "sha256": rc.sha256_file(package_path),
        "size_bytes": package_path.stat().st_size,
        "centre_version_needed": centre_needed, "entry_point": f"{module_id}-app",
        "health_check": manifest["health_check"], "licence": "AGPL-3.0-only",
        "repo": manifest["repo"], "systems": ["mewos"], "rollback_version": None,
    }


def write_registry(registry: Path, entries: list[dict], private_key: Path) -> None:
    index = {"schema_version": 1, "registry": "Mewlith module registry",
             "generated_for": "test", "entries": entries}
    (registry / "index.json").write_text(json.dumps(index, indent=2, sort_keys=True))
    signature = rc.sign_index(index, private_key)
    (registry / "index.json.sig").write_text(json.dumps(signature, indent=2))


@pytest.fixture()
def centre(tmp_path, monkeypatch):
    home = tmp_path / "mewlith"
    registry = home / "registry"
    registry.mkdir(parents=True)
    (home / "centre").mkdir()
    for filename in ("mewlith_centre.py", "tokens.css", "modules.json"):
        (home / "centre" / filename).write_bytes((CENTRE_DIR / filename).read_bytes())
    private_key = tmp_path / "private.pem"
    rc.generate_keypair(private_key, registry / "prototype-public.pem")
    monkeypatch.setenv("MEWLITH_HOME", str(home))
    monkeypatch.setenv("MEWLITH_REGISTRY", str(registry))
    monkeypatch.setenv("MEWLITH_CHANNEL", "preview")
    if "mewlith_centre" in sys.modules:
        module = importlib.reload(sys.modules["mewlith_centre"])
    else:
        module = importlib.import_module("mewlith_centre")
    module.HOME = home
    module.REGISTRY = registry
    return module, home, registry, private_key


def test_install_from_signed_registry(centre):
    module, home, registry, key = centre
    write_registry(registry, [make_package(registry, "media", "Mew Media Player", "0.1.0")], key)
    assert module.main(["install", "media"]) == 0
    state = module.load_state()
    assert state["modules"]["media"]["version"] == "0.1.0"
    assert (home / "modules/media/0.1.0/module.json").exists()
    assert module.main(["health"]) == 0


def test_update_alone_then_rollback(centre):
    module, home, registry, key = centre
    write_registry(registry, [
        make_package(registry, "media", "Mew Media Player", "0.1.0"),
        make_package(registry, "icons", "Icons and Themes", "1.0.0"),
    ], key)
    assert module.main(["install", "media"]) == 0
    assert module.main(["install", "icons"]) == 0
    write_registry(registry, [
        make_package(registry, "media", "Mew Media Player", "0.1.0"),
        make_package(registry, "media", "Mew Media Player", "0.1.1"),
        make_package(registry, "icons", "Icons and Themes", "1.0.0"),
    ], key)
    assert module.main(["update", "media"]) == 0
    state = module.load_state()
    assert state["modules"]["media"]["version"] == "0.1.1"
    assert state["modules"]["media"]["rollback_version"] == "0.1.0"
    assert state["modules"]["icons"]["version"] == "1.0.0"  # untouched
    assert module.main(["rollback", "media"]) == 0
    assert module.load_state()["modules"]["media"]["version"] == "0.1.0"
    assert module.load_state()["modules"]["icons"]["version"] == "1.0.0"


def test_tampered_package_refused(centre):
    module, home, registry, key = centre
    entry = make_package(registry, "media", "Mew Media Player", "0.1.0")
    write_registry(registry, [entry], key)
    package = registry / entry["package"]
    package.write_bytes(package.read_bytes() + b"tamper")
    assert module.main(["install", "media"]) == 2
    assert module.load_state()["modules"] == {}


def test_tampered_index_refused(centre):
    module, home, registry, key = centre
    write_registry(registry, [make_package(registry, "media", "Mew Media Player", "0.1.0")], key)
    index = json.loads((registry / "index.json").read_text())
    index["entries"][0]["version"] = "9.9.9"
    (registry / "index.json").write_text(json.dumps(index))
    assert module.main(["install", "media"]) == 2
    assert module.load_state()["modules"] == {}


def test_incompatible_centre_refused(centre):
    module, home, registry, key = centre
    write_registry(registry, [
        make_package(registry, "media", "Mew Media Player", "0.1.0",
                     centre_needed=">=9.0.0,<10.0.0"),
    ], key)
    assert module.main(["install", "media"]) == 2
    assert module.load_state()["modules"] == {}


def test_check_reports_exact_counts(centre, capsys):
    module, home, registry, key = centre
    write_registry(registry, [make_package(registry, "media", "Mew Media Player", "0.1.0")], key)
    assert module.main(["install", "media"]) == 0
    write_registry(registry, [
        make_package(registry, "media", "Mew Media Player", "0.1.0"),
        make_package(registry, "media", "Mew Media Player", "0.1.1"),
    ], key)
    capsys.readouterr()
    assert module.main(["check"]) == 0
    out = capsys.readouterr().out
    assert "1 update(s), 0 refused, 0 current" in out
