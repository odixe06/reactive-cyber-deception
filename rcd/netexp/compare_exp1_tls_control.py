"""Trial (user, 2026-10-22; not part of the official results): is the gap to the paper's Table 2 an artefact of
comparing the window before the redirection with the window after it inside one run?

    python -m rcd.netexp.run_exp1_tls --reps 5 --config exp1_tls_ctrl.yaml --out results/trial/exp1_tls_ctrl
    python -m rcd.netexp.compare_exp1_tls_control --red results/exp1_tls --ctrl results/trial/exp1_tls_ctrl
For rep k of each protocol, the redirected run's window [r, r + W] (r = redirection time from the first packet
of the flow) is compared with the same window of control run k, where the alert is only logged. Control k
against control k+1 on the same windows gives the spread between runs with no redirection at all, and the
in-run comparison analyze_exp1_tls makes ([r - w, r] against [r, r + w]) is repeated on the control run, where
nothing happens at r, next to the redirected run. Metrics
as in analyze_exp1_tls (attacker-side RTT, here the median, bulk throughput, retransmissions, KS over 500 IPIs).
Writes <ctrl>/compare.csv.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from .analyze_exp1_tls import BULK_FROM_CLIENT, SERVER_PORT, WIN, read_flow, retrans_rate, rtt_samples

W = 20.0


def window(run: Path, proto: str, r: float, w: float) -> dict:
    """Attacker-side metrics of `run` in [r, r + w] seconds after its flow's first packet."""
    df = read_flow(run / "a1.pcap", SERVER_PORT[proto])
    t0 = df.t.min()
    lo, hi = t0 + r, t0 + r + w
    rtt = rtt_samples(df)
    bulk = df[df.c2s == BULK_FROM_CLIENT[proto]]
    b = bulk[(bulk.t >= lo) & (bulk.t <= hi)]
    # median: a few samples wait for the receiver's delayed-ACK timer and move the mean of a run by up to
    # 30 ms, while the median stays within 1 ms of the path RTT in every run (2026-10-23)
    return {"rtt": rtt[(rtt.t >= lo) & (rtt.t <= hi)].rtt_ms.median(), "th": b.len.sum() * 8 / w / 1e6,
            "retrans": retrans_rate(b), "ipi": np.diff(b.t.to_numpy())}


def redirection(run: Path, proto: str) -> float | None:
    ev = pd.read_csv(run / "controller" / "events.csv")
    done = ev[ev.event == "handover_done"]["t"]
    if not len(done):
        return None
    return float(done.iloc[0]) - read_flow(run / "a1.pcap", SERVER_PORT[proto]).t.min()


def compare(a: dict, b: dict) -> dict:
    n = min(len(a["ipi"]), len(b["ipi"])) // WIN
    ps = [ks_2samp(a["ipi"][i * WIN:(i + 1) * WIN], b["ipi"][i * WIN:(i + 1) * WIN]).pvalue for i in range(n)]
    return {"rtt_test": a["rtt"], "rtt_ref": b["rtt"], "d_rtt_ms": a["rtt"] - b["rtt"],
            "th_test": a["th"], "th_ref": b["th"], "d_th_pct": 100 * (a["th"] - b["th"]) / b["th"] if b["th"] else np.nan,
            "retrans_pct": a["retrans"], "ks_windows": n,
            "ks_p_min": min(ps) if ps else np.nan, "ks_p_median": float(np.median(ps)) if ps else np.nan}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--red", type=Path, default=Path("results/exp1_tls"))
    ap.add_argument("--ctrl", type=Path, default=Path("results/trial/exp1_tls_ctrl"))
    a = ap.parse_args()
    rows = []
    for proto in SERVER_PORT:
        ctrls = sorted((d for d in a.ctrl.glob(f"{proto}_r*") if (d / "meta.json").exists()),
                       key=lambda d: int(d.name.rsplit("_r", 1)[1]))
        for i, c in enumerate(ctrls):
            red = a.red / c.name
            r = redirection(red, proto) if (red / "meta.json").exists() else None
            if r is None:
                continue
            seconds = json.loads((c / "meta.json").read_text())["seconds"]
            w = min(W, seconds - 3 - r)
            ref = window(c, proto, r, w)
            post = window(red, proto, r, w)
            rows.append({"proto": proto, "pair": "redirect_vs_control", "test": red.name, "ref": c.name,
                         "r_s": round(r, 2), "w_s": round(w, 2), **compare(post, ref)})
            wi = min(W, r, seconds - 3 - r)   # in-run windows of equal length on both sides of r
            for name, run, after in (("in_run_redirect", red, window(red, proto, r, wi)),
                                     ("in_run_control", c, window(c, proto, r, wi))):
                rows.append({"proto": proto, "pair": name, "test": run.name, "ref": run.name, "r_s": round(r, 2),
                             "w_s": round(wi, 2), **compare(after, window(run, proto, r - wi, wi))})
            if i + 1 < len(ctrls):   # no redirection on either side: the spread between two runs
                rows.append({"proto": proto, "pair": "control_vs_control", "test": ctrls[i + 1].name, "ref": c.name,
                             "r_s": round(r, 2), "w_s": round(w, 2), **compare(window(ctrls[i + 1], proto, r, w), ref)})
    df = pd.DataFrame(rows)
    df.to_csv(a.ctrl / "compare.csv", index=False)
    df["ks_ok"] = df.ks_p_min > 0.10
    df["d_rtt_ok"] = df.d_rtt_ms <= 3
    df["d_th_ok"] = df.d_th_pct.abs() <= 2
    cols = ["rtt_test", "rtt_ref", "d_rtt_ms", "th_test", "th_ref", "d_th_pct", "retrans_pct", "ks_p_min",
            "ks_p_median", "ks_windows", "d_rtt_ok", "d_th_ok", "ks_ok"]
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(df.groupby(["proto", "pair"])[cols].mean().round(3))
        print(df.groupby(["proto", "pair"]).size().rename("n"))


if __name__ == "__main__":
    main()
