"""What the attacker's session received, by response hash, around handover_done.

    python -m experiments.exp1_spe.content --root <root>/redirect_d
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from experiments.exp1_spe.ks import handover_done


def classify(rows: list[dict], real: str, honey: str | None, done: float | None) -> dict:
    """Counts by response content; requests sent after `done` are the ones that must not get real data."""
    out = {"ok": 0, "failed": 0, "before": {"real": 0, "honey": 0, "other": 0}, "after": {"real": 0, "honey": 0, "other": 0}}
    for r in rows:
        if r["status"] != "200":
            out["failed"] += 1
            continue
        out["ok"] += 1
        kind = "real" if r["sha256"] == real else "honey" if r["sha256"] == honey else "other"
        out["after" if done is not None and float(r["t_request"]) >= done else "before"][kind] += 1
    return out


def run_report(run: Path) -> dict:
    hashes = json.loads((run / "content_hashes.json").read_text())
    with (run / "content.csv").open() as fh:
        rows = list(csv.DictReader(fh))
    sizes = {r["size"] for r in rows if r["status"] == "200"}
    return {**classify(rows, hashes["real"], hashes["honey"], handover_done(run)), "sizes": sorted(sizes)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, required=True)
    a = ap.parse_args()
    for run in sorted(p for p in a.root.iterdir() if p.is_dir()):
        print(run.name, json.dumps(run_report(run)))


if __name__ == "__main__":
    main()
