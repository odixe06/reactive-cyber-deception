"""What the attacker's session received, by response hash, around handover_done.

    python -m experiments.exp1_spe.content --root <root>/redirect_d
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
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


def application_report(run: Path) -> dict:
    """Reconcile the attempt ledger, retaining pending/failed and in-flight responses."""
    hashes = json.loads((run / 'content_hashes.json').read_text())
    with (run / 'content.requests.csv').open() as fh:
        attempts = list(csv.DictReader(fh))
    with (run / 'content.csv').open() as fh:
        rows = list(csv.DictReader(fh))
    requested = Counter(row['stream'] for row in attempts)
    terminal = Counter(row['stream'] for row in rows)
    request_times = {row['stream']: row['t_request'] for row in attempts}
    cut = handover_done(run)
    phases = {name: {'real': 0, 'honey': 0, 'other': 0, 'failed': 0}
              for name in ('before', 'inflight', 'after', 'uncut')}
    for row in rows:
        phase = 'uncut' if cut is None else 'after' if float(row['t_request']) >= cut else (
            'before' if float(row['t_done']) < cut else 'inflight')
        kind = 'failed' if row['status'] != '200' else 'real' if row['sha256'] == hashes['real'] else (
            'honey' if hashes['honey'] is not None and row['sha256'] == hashes['honey'] else 'other')
        phases[phase][kind] += 1
    return {'attempted': len(attempts), 'terminal': len(rows),
            'missing_terminal': sum((requested - terminal).values()),
            'unexpected_terminal': sum((terminal - requested).values()),
            'duplicate_attempts': sum(n - 1 for n in requested.values()),
            'duplicate_terminal': sum(n - 1 for n in terminal.values()),
            'request_time_mismatches': sum(row['t_request'] != request_times[row['stream']]
                                           for row in rows if row['stream'] in request_times),
            'request_ids_increasing': all(int(b['stream']) > int(a['stream']) for a, b in zip(attempts, attempts[1:])),
            'failed': sum(row['status'] != '200' for row in rows),
            'successful_sizes': sorted({int(row['size']) for row in rows if row['status'] == '200'}),
            'handover_done': cut, 'phases': phases}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, required=True)
    a = ap.parse_args()
    for run in sorted(p for p in a.root.iterdir() if p.is_dir()):
        print(run.name, json.dumps(run_report(run)))


if __name__ == "__main__":
    main()
