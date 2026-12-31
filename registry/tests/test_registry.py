import copy
import json
import sys
from pathlib import Path

import pytest

REGISTRY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REGISTRY / "tools"))

from build_index import build_entry, build_index
from registry_common import RegistryError, generate_keypair, sign_index, verify_index
from update_check import check_updates

MANIFEST = {
    "schema_version": 1,
    "id": "media",
    "name": "Mew Media Player",
    "version": "0.2.0",
    "centre_version_needed": ">=0.1.0,<1.0.0",
    "entry_point": "mew-media-player",
    "health_check": ["python", "-m", "mew_media_player.manifest", "--health-check"],
    "channels": ["preview", "stable"],
    "systems": ["mewos", "windows", "macos", "linux"],
    "licence": "AGPL-3.0-only",
    "repo": "https://github.com/ymmiah/MewMedia",
}


@pytest.fixture()
def seeded(tmp_path):
    manifest_path = tmp_path / "module.json"
    package_path = tmp_path / "mew-media-0.2.0.tar.gz"
    manifest_path.write_text(json.dumps(MANIFEST), encoding="utf-8")
    package_path.write_bytes(b"real package bytes for hashing")
    entry = build_entry(manifest_path, package_path, "preview", "0.1.0")
    return build_index([entry]), entry


def test_index_build_has_real_hash_size_and_rollback(seeded):
    index, entry = seeded
    assert index["entries"] == [entry]
    assert len(entry["sha256"]) == 64
    assert entry["size_bytes"] == len(b"real package bytes for hashing")
    assert entry["rollback_version"] == "0.1.0"
    assert entry["centre_version_needed"] == ">=0.1.0,<1.0.0"


def test_signature_verify_passes_and_tamper_fails(seeded, tmp_path):
    index, _ = seeded
    private_key = tmp_path / "private.pem"
    public_key = tmp_path / "public.pem"
    generate_keypair(private_key, public_key)
    signature = sign_index(index, private_key)
    assert verify_index(index, signature, public_key) is True

    tampered = copy.deepcopy(index)
    tampered["entries"][0]["version"] = "9.9.9"
    assert verify_index(tampered, signature, public_key) is False


def test_update_available_detected_on_preview(seeded):
    index, _ = seeded
    result = check_updates(index, {
        "centre_version": "0.1.0",
        "channel": "preview",
        "modules": {"media": "0.1.0"},
    })
    assert result["counts"] == {"updates": 1, "refused": 0, "already_current": 0}
    assert result["updates_available"][0]["available_version"] == "0.2.0"
    assert result["updates_available"][0]["rollback_version"] == "0.1.0"


def test_stable_channel_does_not_see_preview(seeded):
    index, _ = seeded
    result = check_updates(index, {
        "centre_version": "0.1.0",
        "channel": "stable",
        "modules": {"media": "0.1.0"},
    })
    assert result["counts"] == {"updates": 0, "refused": 0, "already_current": 1}


def test_incompatible_centre_is_refused_plainly(seeded):
    index, _ = seeded
    result = check_updates(index, {
        "centre_version": "1.0.0",
        "channel": "preview",
        "modules": {"media": "0.1.0"},
    })
    assert result["counts"] == {"updates": 0, "refused": 1, "already_current": 0}
    assert "Update refused" in result["refused"][0]["reason"]


def test_already_current_and_bad_rollback_refused(seeded, tmp_path):
    index, _ = seeded
    result = check_updates(index, {
        "centre_version": "0.1.0",
        "channel": "preview",
        "modules": {"media": "0.2.0"},
    })
    assert result["already_current"] == ["media"]

    manifest_path = tmp_path / "module.json"
    package_path = tmp_path / "package.tar.gz"
    manifest_path.write_text(json.dumps(MANIFEST), encoding="utf-8")
    package_path.write_bytes(b"x")
    with pytest.raises(RegistryError):
        build_entry(manifest_path, package_path, "preview", "0.2.0")
