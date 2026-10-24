"""Inventory project backup without emitting credential values.

The owner allows this lab's generated SSH/TLS keys and VM images in the private backup.
Real API/account credentials and .env are excluded. Run as root to read lab key files.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reuse", type=Path)
    args = parser.parse_args()
    root, out = args.root.resolve(), args.out.resolve()
    cached = {}
    if args.reuse:
        cached = {row["path"]: row for row in map(json.loads, args.reuse.read_text().splitlines())}
    out.mkdir(parents=True, exist_ok=True)
    needles = []
    env = root / ".env"
    if env.is_file():
        for line in env.read_text().splitlines():
            if "=" not in line or line.lstrip().startswith("#"):
                continue
            key, value = line.split("=", 1)
            value = value.strip().strip("\"'")
            if re.search(r"KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL", key, re.I) and len(value) >= 12:
                needles.append((key.strip(), value.encode()))
    patterns = {
        "google-api-key": rb"AIza[0-9A-Za-z_-]{30,}",
        "groq-token": rb"gsk_[0-9A-Za-z]{24,}",
        "github-token": rb"(?:gh[pousr]_[0-9A-Za-z]{25,}|github_pat_[0-9A-Za-z_]{30,})",
        "huggingface-token": rb"hf_[0-9A-Za-z]{25,}",
        "openai-token": rb"(?<![0-9A-Za-z_-])sk-(?:proj-)?[0-9A-Za-z_-]{30,}",
        "jwt": rb"eyJ[0-9A-Za-z_-]{15,}\.[0-9A-Za-z_-]{15,}\.[0-9A-Za-z_-]{15,}",
    }
    patterns = {name: re.compile(pattern) for name, pattern in patterns.items()}
    excluded, rows = [], []
    total = 0
    reported = time.monotonic()
    for base, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for name in sorted(names):
            file = Path(base) / name
            rel = str(file.relative_to(root))
            if (name == ".env" or (name.startswith(".env.") and name != ".env.example")
                    or name in ("credentials.json", "token", "stored_tokens") or name.endswith(".mcp-token")):
                excluded.append({"path": rel, "reason": "real credential/config file"})
                continue
            if file.is_symlink():
                raise RuntimeError(f"Review symlink before backup: {rel}")
            stat = file.stat()
            previous = cached.get(rel)
            if previous and previous["size"] == stat.st_size and previous["mtime_ns"] == stat.st_mtime_ns:
                rows.append({**previous, "mode": stat.st_mode & 0o777})
                total += stat.st_size
                continue
            digest, findings, tail = hashlib.sha256(), set(), b""
            with file.open("rb") as fh:
                while chunk := fh.read(4 * 1024 * 1024):
                    digest.update(chunk)
                    data = tail + chunk
                    for key, value in needles:
                        if value in data:
                            findings.add("env credential: " + key)
                    for key, pattern in patterns.items():
                        if pattern.search(data):
                            findings.add(key)
                    tail = data[-2048:]
            total += stat.st_size
            if findings:
                excluded.append({"path": rel, "reason": sorted(findings)})
            else:
                rows.append({"path": rel, "size": stat.st_size, "sha256": digest.hexdigest(),
                             "mode": stat.st_mode & 0o777, "mtime_ns": stat.st_mtime_ns})
            if time.monotonic() - reported > 20:
                print(f"scanned {len(rows)} files, {total / 1e9:.2f} GB", flush=True)
                reported = time.monotonic()
    with (out / "project-files.jsonl").open("w") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")
    (out / "excluded-sensitive.json").write_text(json.dumps(excluded, indent=2) + "\n")
    with (out / "project-files.nul").open("wb") as fh:
        for row in rows:
            fh.write(os.fsencode(row["path"]) + b"\0")
    print(json.dumps({"included_files": len(rows), "included_bytes": sum(r["size"] for r in rows),
                      "excluded": excluded}), flush=True)


if __name__ == "__main__":
    main()
