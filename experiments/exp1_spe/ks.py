"""KS of ks_protocol.json: first 500 bulk-direction payload IPI after handover_done, redirect vs matched control
at the same offset from the flow's first packet. One D per run, judged against control-vs-control D of the same cell;
too few IPI gives None (N/A, never a pass).

    python -m experiments.exp1_spe.ks --redirect <root>/redirect --control <root>/control
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, ks_2samp

from rcd.netexp.analyze_exp1_tls import BULK_FROM_CLIENT, SERVER_PORT, read_flow

N_IPI = 500
ALPHA = 0.10
MARGIN = 0.05
MIN_CONTROLS = 6


def handover_done(run: Path) -> float | None:
    with (run / "controller/events.csv").open() as fh:
        for row in csv.reader(fh):
            if len(row) > 1 and row[1] == "handover_done":
                return float(row[0])
    return None


def bulk_ticks(run: Path, proto: str) -> tuple[np.ndarray, int, int]:
    """Integer capture ticks of bulk payload packets, the flow's first tick, ticks per second."""
    df = read_flow(run / "a1.pcap", SERVER_PORT[proto])
    bulk = df[(df.c2s == BULK_FROM_CLIENT[proto]) & (df.len > 0)]
    return bulk.t_ticks.to_numpy(), int(df.t_ticks.min()), df.attrs["timestamp_resolution"]


def first_ipi(ticks: np.ndarray, start: int, n: int = N_IPI) -> np.ndarray | None:
    """n intervals need n + 1 packets at or after `start`."""
    after = np.sort(ticks[ticks >= start])
    return np.diff(after[:n + 1]) if len(after) > n else None


def ks_pair(a: np.ndarray | None, b: np.ndarray | None) -> dict:
    if a is None or b is None:
        return {"p": None, "d": None}
    r = ks_2samp(a, b)
    return {"p": float(r.pvalue), "d": float(r.statistic)}


def run_pair(redirect: Path, control: Path, proto: str) -> dict:
    rt, r0, res = bulk_ticks(redirect, proto)
    ct, c0, _ = bulk_ticks(control, proto)
    done = round(handover_done(redirect) * res)
    offset = done - r0
    a, b = first_ipi(rt, done), first_ipi(ct, c0 + offset)
    return {"offset_s": round(offset / res, 3), "n_post_redirect": int((rt >= done).sum()),
            "n_post_control": int((ct >= c0 + offset).sum()), **ks_pair(a, b)}


def empirical_p(d: float, null: np.ndarray) -> float:
    """(b + 1) / (m + 1): never zero, valid for a finite null sample."""
    return float((1 + (null >= d).sum()) / (len(null) + 1))


def detection_report(scores: list[float], nulls: list[np.ndarray]) -> dict:
    p = [empirical_p(d, n) for d, n in zip(scores, nulls)]
    hits = sum(x <= ALPHA for x in p)
    ci = binomtest(hits, len(p)).proportion_ci(method="wilson")
    return {"n": len(p), "run_p": p, "detection_rate": hits / len(p), "ci95": [ci.low, ci.high],
            "not_detected": hits / len(p) <= ALPHA + MARGIN,
            "excess_d": float(np.median(scores) - np.median(np.concatenate(nulls)))}


def control_null(controls: list[tuple[np.ndarray, int]], offset: int, skip: int) -> np.ndarray:
    """D of every pair of controls except `skip`, all sampled at the same offset."""
    samples = [first_ipi(t, c0 + offset) for i, (t, c0) in enumerate(controls) if i != skip]
    ds = [ks_pair(a, b)["d"] for i, a in enumerate(samples) for b in samples[i + 1:]]
    return np.array([d for d in ds if d is not None])


def cell_report(redirect_root: Path, control_root: Path, proto: str) -> dict:
    names = sorted(p.name for p in redirect_root.glob(f"{proto}_r*") if (control_root / p.name).is_dir())
    pairs = [run_pair(redirect_root / n, control_root / n, proto) for n in names]
    out = {"proto": proto, "runs": names, "d": [p["d"] for p in pairs], "scipy_p_reference": [p["p"] for p in pairs]}
    if len(names) < MIN_CONTROLS or any(p["d"] is None for p in pairs):
        return {**out, "verdict": "N/A"}
    controls = []
    for n in names:
        ticks, first, _ = bulk_ticks(control_root / n, proto)
        controls.append((ticks, first))
    res = bulk_ticks(redirect_root / names[0], proto)[2]
    nulls = [control_null(controls, round(p["offset_s"] * res), i) for i, p in enumerate(pairs)]
    return {**out, **detection_report(out["d"], nulls)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--redirect", type=Path, required=True)
    ap.add_argument("--control", type=Path, required=True)
    a = ap.parse_args()
    for proto in ("ssh", "h2", "mqtt"):
        print(json.dumps(cell_report(a.redirect, a.control, proto)))


if __name__ == "__main__":
    main()
