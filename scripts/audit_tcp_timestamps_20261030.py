"""P4 attacker view of TCP timestamps across the cut (2026-10-30): coldboot vs restored clone, from a1.pcap.

Server->client TSval of the attacker's connection: TSval step at handover_done relative to the pre-cut
trend (TSval per wall second), the post-cut rate, and whether TSval ever goes backwards. The controller
shifts the clone's TSval by dts, so the step should be ~0 whatever the clone's uptime.
"""
import csv
import json
from pathlib import Path

import numpy as np

from rcd.netexp.analyze_exp1_tls import read_flow

ROOT = Path("results/trial/pipeline")
COHORTS = {"p4_restore_exp2_20261030": ["blocking_ack_cold", "async_cold", "async_restore", "blocking_ack_ts", "async_restore_ts", "async_restore_ts2"],
           "p1_opid_exp2_20261030": ["control"]}
OUT = ROOT / "p4_identity_20261030/tcp_timestamps.json"


def main():
    rows = []
    for cohort, arms in COHORTS.items():
        for arm in arms:
            for run in sorted((ROOT / cohort / arm).glob("*_r?")):
                f = read_flow(run / "a1.pcap", 11111)
                s = f[~f.c2s & f.tsval.notna()]
                ev = [r for r in csv.DictReader((run / "controller/events.csv").open()) if r["event"] == "handover_done"]
                row = {"cohort": cohort, "arm": arm, "run": run.name}
                t, ts = s.t.to_numpy(), s.tsval.to_numpy(np.float64)
                row["tsval_backwards"] = int((np.diff(ts) < 0).sum())
                row["redirected_in_session"] = bool(ev) and bool((t >= float(ev[0]["t"])).sum() > 2)
                cut = float(ev[0]["t"]) if ev else None
                if cut is not None and (t >= cut).sum() > 2:  # async coldboot: handover after the last packet
                    pre, post = t < cut, t >= cut
                    k, b = np.polyfit(t[pre], ts[pre], 1)
                    k2 = np.polyfit(t[post], ts[post], 1)[0]
                    row.update(rate_pre_hz=round(float(k), 1), rate_post_hz=round(float(k2), 1),
                               step_at_cut_ms=round(float(ts[post][0] - (k * t[post][0] + b)), 1),
                               gap_s=round(float(t[post][0] - t[pre][-1]), 3), dts=json.loads(ev[0]["detail"])["dts"])
                rows.append(row)
                print(row, flush=True)
    OUT.write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    main()
