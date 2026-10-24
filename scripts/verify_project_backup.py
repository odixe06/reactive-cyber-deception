"""Verify restored project files against the snapshot manifest (no external dependencies)."""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--root", type=Path, required=True)
parser.add_argument("--manifest", type=Path, required=True)
args = parser.parse_args()
failures = []
count = 0
for line in args.manifest.read_text().splitlines():
    row = json.loads(line)
    path = args.root / row["path"]
    if not path.is_file():
        failures.append({"path": row["path"], "reason": "missing"})
        continue
    with path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    if path.stat().st_size != row["size"] or digest != row["sha256"]:
        failures.append({"path": row["path"], "reason": "size/hash mismatch"})
    count += 1
print(json.dumps({"checked_files": count, "failures": failures}, indent=2))
raise SystemExit(bool(failures))
