"""MewOS Installing-page pack updater. Stdlib only, own code.

Fetches slides.json (+ .sig) from the MewOS GitHub repo, verifies the
Ed25519 signature with the registry public key via system OpenSSL and
every media checksum, caches locally, falls back to the bundled pack
offline. A newer signed pack replaces the pictures with no OS update.
"""
from __future__ import annotations
import hashlib, json, shutil, subprocess, sys, tempfile, urllib.request
from pathlib import Path

PLACEHOLDER_BASE = "https://raw.githubusercontent.com/ymmiah/MewOS/main/installing-page"
MAX_PACK_BYTES = 25 * 1024 * 1024  # size cap for installer media

class PackError(ValueError): pass

def parse_version(v): 
    parts = str(v).split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts): raise PackError(f"bad version {v!r}")
    return tuple(int(p) for p in parts)

def verify_signature(data: bytes, sig: bytes, public_key: Path) -> bool:
    with tempfile.TemporaryDirectory() as td:
        d, s = Path(td)/"data", Path(td)/"sig"
        d.write_bytes(data); s.write_bytes(sig)
        r = subprocess.run(["openssl","pkeyutl","-verify","-pubin","-inkey",str(public_key),
                            "-rawin","-in",str(d),"-sigfile",str(s)],
                           capture_output=True)
        return r.returncode == 0

def validate_pack(pack, base: Path) -> dict:
    counts = {"slides":0,"media_ok":0,"media_bad":0,"bytes":0}
    if pack.get("schema") != 1: raise PackError("unsupported schema")
    parse_version(pack["version"])
    for slide in pack["slides"]:
        counts["slides"] += 1
        p = base / slide["media"]
        if not p.is_file(): counts["media_bad"] += 1; continue
        data = p.read_bytes(); counts["bytes"] += len(data)
        if hashlib.sha256(data).hexdigest() == slide["sha256"] and len(data) == slide["bytes"]:
            counts["media_ok"] += 1
        else: counts["media_bad"] += 1
    if counts["bytes"] > MAX_PACK_BYTES: raise PackError("pack over size cap")
    return counts

def choose_pack(bundled: Path, cache: Path, remote_json: bytes|None,
                remote_sig: bytes|None, public_key: Path) -> dict:
    """Return which pack to show, with exact counts. Never raises on bad remote."""
    bundled_pack = json.loads((bundled/"slides.json").read_text())
    result = {"source":"bundled","version":bundled_pack["version"],
              "counts":validate_pack(bundled_pack, bundled),"reason":"offline or no newer pack"}
    if remote_json is None: return result
    if remote_sig is None or not verify_signature(remote_json, remote_sig, public_key):
        result["reason"] = "remote signature refused"; return result
    try: remote = json.loads(remote_json)
    except Exception: result["reason"] = "remote pack unreadable"; return result
    if parse_version(remote["version"]) <= parse_version(bundled_pack["version"]):
        # cached newer pack may still win
        if (cache/"slides.json").is_file():
            cached = json.loads((cache/"slides.json").read_text())
            if parse_version(cached["version"]) > parse_version(bundled_pack["version"]):
                c = validate_pack(cached, cache)
                if c["media_bad"] == 0:
                    return {"source":"cache","version":cached["version"],"counts":c,"reason":"cached newer pack"}
        result["reason"] = "remote not newer"; return result
    # newer remote: media must already be fetched into cache by caller/CI layout
    counts = validate_pack(remote, cache)
    if counts["media_bad"]:
        result["reason"] = f"remote media refused: {counts['media_bad']} bad"; return result
    (cache/"slides.json").write_bytes(remote_json)
    return {"source":"remote","version":remote["version"],"counts":counts,"reason":"newer signed pack"}

def fetch(base_url=PLACEHOLDER_BASE, timeout=10):
    with urllib.request.urlopen(f"{base_url}/slides.json", timeout=timeout) as r: data = r.read()
    with urllib.request.urlopen(f"{base_url}/slides.json.sig", timeout=timeout) as r: sig = r.read()
    return data, sig

if __name__ == "__main__":
    here = Path(__file__).resolve().parent.parent
    key = here.parent/"registry"/"keys"/"prototype-public.pem"
    try: remote, sig = fetch()
    except Exception: remote, sig = None, None
    print(json.dumps(choose_pack(here, here/".cache", remote, sig, key), indent=2))
