import hashlib, json, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent/"tools"))
from update_pack import choose_pack, validate_pack, parse_version, PackError
import pytest
ROOT = Path(__file__).parent.parent
def _keypair(tmp):
    priv, pub = tmp/"priv.pem", tmp/"pub.pem"
    if not priv.exists():
        subprocess.run(["openssl","genpkey","-algorithm","ED25519","-out",str(priv)],check=True,capture_output=True)
        subprocess.run(["openssl","pkey","-in",str(priv),"-pubout","-out",str(pub)],check=True,capture_output=True)
    return priv, pub

def make_pack(tmp, version):
    d = tmp/f"pack{version}"; (d/"media").mkdir(parents=True)
    img = b"fake-image-" + version.encode(); (d/"media"/"a.jpg").write_bytes(img)
    pack = {"schema":1,"version":version,"slides":[{"id":"a","title":"A","text":"t",
      "media":"media/a.jpg","media_type":"image","duration_seconds":7,"module":"centre",
      "sha256":hashlib.sha256(img).hexdigest(),"bytes":len(img)}]}
    (d/"slides.json").write_text(json.dumps(pack)); return d, pack

def sign(data, tmp):
    src, sig = tmp/"d.bin", tmp/"d.sig"; src.write_bytes(data)
    subprocess.run(["openssl","pkeyutl","-sign","-inkey",str(_keypair(tmp)[0]),
                    "-rawin","-in",str(src),"-out",str(sig)], check=True)
    return sig.read_bytes()

def test_bundled_pack_valid():
    pack = json.loads((ROOT/"slides.json").read_text())
    c = validate_pack(pack, ROOT)
    assert c["slides"] == 10 and c["media_ok"] == 10 and c["media_bad"] == 0

def test_offline_fallback(tmp_path):
    bundled,_ = make_pack(tmp_path,"0.1.0")
    r = choose_pack(bundled, tmp_path/"cache", None, None, _keypair(tmp_path)[1])
    assert r["source"] == "bundled" and r["counts"]["media_ok"] == 1

def test_newer_signed_pack_wins(tmp_path):
    bundled,_ = make_pack(tmp_path,"0.1.0"); cache,_ = make_pack(tmp_path,"0.2.0")
    remote = (cache/"slides.json").read_bytes()
    r = choose_pack(bundled, cache, remote, sign(remote,tmp_path), _keypair(tmp_path)[1])
    assert r["source"] == "remote" and r["version"] == "0.2.0"

def test_tampered_signature_refused(tmp_path):
    bundled,_ = make_pack(tmp_path,"0.1.0"); cache,_ = make_pack(tmp_path,"0.2.0")
    remote = (cache/"slides.json").read_bytes(); sig = bytearray(sign(remote,tmp_path)); sig[0]^=1
    r = choose_pack(bundled, cache, remote, bytes(sig), _keypair(tmp_path)[1])
    assert r["source"] == "bundled" and "refused" in r["reason"]

def test_older_remote_ignored(tmp_path):
    bundled,_ = make_pack(tmp_path,"0.2.0"); cache,_ = make_pack(tmp_path,"0.1.0")
    remote = (cache/"slides.json").read_bytes()
    r = choose_pack(bundled, cache, remote, sign(remote,tmp_path), _keypair(tmp_path)[1])
    assert r["source"] == "bundled" and r["version"] == "0.2.0"

def test_bad_media_checksum_refused(tmp_path):
    bundled,_ = make_pack(tmp_path,"0.1.0"); cache,_ = make_pack(tmp_path,"0.2.0")
    (cache/"media"/"a.jpg").write_bytes(b"tampered!")
    remote = (cache/"slides.json").read_bytes()
    r = choose_pack(bundled, cache, remote, sign(remote,tmp_path), _keypair(tmp_path)[1])
    assert r["source"] == "bundled" and r["counts"]["media_ok"] == 1

def test_bad_version():
    with pytest.raises(PackError): parse_version("1.0")
