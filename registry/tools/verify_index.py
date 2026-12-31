#!/usr/bin/env python3
"""Verify index.json against its Ed25519 signature."""
import argparse, json
from pathlib import Path
from registry_common import verify_index

parser = argparse.ArgumentParser()
parser.add_argument("--index", default="index.json")
parser.add_argument("--signature", default="index.json.sig")
parser.add_argument("--public-key", required=True)
args = parser.parse_args()
ok = verify_index(
    json.loads(Path(args.index).read_text(encoding="utf-8")),
    json.loads(Path(args.signature).read_text(encoding="utf-8")),
    Path(args.public_key),
)
print("Signature OK." if ok else "Signature FAILED.")
raise SystemExit(0 if ok else 2)
