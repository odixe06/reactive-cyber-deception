"""Download hash-verified author KVM sources; keep the original files unmodified."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "experiments/exp2/baseline/author_source_manifest.json"


def prepare():
    manifest = json.loads(MANIFEST.read_text())
    target = ROOT / "data/cache/exp2-author" / manifest["commit"]
    target.mkdir(parents=True, exist_ok=True)
    for name, expected in manifest["files"].items():
        path = target / name
        if not path.exists():
            url = f"https://raw.githubusercontent.com/{manifest['repository']}/{manifest['commit']}/{manifest['directory']}/{name}"
            with urllib.request.urlopen(url, timeout=30) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != expected:
                raise RuntimeError(f"Upstream hash mismatch: {name}")
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise RuntimeError(f"Local author source modified: {path}")
    return target


if __name__ == "__main__":
    print(prepare())
