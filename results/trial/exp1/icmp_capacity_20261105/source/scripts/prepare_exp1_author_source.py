"""Download hash-verified author sources; keep the original files unmodified."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def prepare():
    manifest = json.loads((ROOT / "controller/rcd_controller/author_source_manifest.json").read_text())
    target = ROOT / "data/cache/exp1-author" / manifest["commit"]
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
