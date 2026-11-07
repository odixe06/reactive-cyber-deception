"""Primary attacker KS unchanged; source/arrival diagnostics are supplemental."""
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp

from rcd.netexp.analyze_exp1_tls import analyse, compare, read_flow, redirection, window
from scripts.audits.run_packet_pacing_trials_20261027 import ARMS, ROOT


def diagnostics(values):
    if not len(values):
        return {"samples": 0}
    return {"samples": len(values), "fraction_le_10us": float(np.mean(values <= 1e-5)),
            "quantiles_us": dict(zip(["p10", "p50", "p90", "p99"],
                map(float, np.quantile(values, [.1, .5, .9, .99]) * 1e6)))}


def ks(a, b):
    tests = [ks_2samp(a[i:i+500], b[i:i+500])
             for i in range(0, min(len(a), len(b)) // 500 * 500, 500)]
    return {"windows": len(tests), "failed_p_le_0_10": sum(t.pvalue <= .1 for t in tests),
            "D_median": float(np.median([t.statistic for t in tests])) if tests else None}


def capture_diagnostics(run, offset):
    arrival = read_flow(run / "a1.pcap", 8443)
    source = read_flow(run / "front.pcap", 8443)
    lo = arrival.t.min() + offset
    high = lo + 20
    output = {}
    for name, flow in [("source", source), ("arrival", arrival)]:
        bulk = flow[(~flow.c2s) & (flow.t >= lo) & (flow.t <= high)]
        intervals = np.diff(bulk.t_ticks.to_numpy(np.int64)) / flow.attrs["timestamp_resolution"]
        output[name] = {**diagnostics(intervals), "payload_gt_1448": int((bulk.len > 1448).sum()),
                        "payload_max": int(bulk.len.max()) if len(bulk) else None}
    # Match first send of the same (sequence, payload length), not arbitrary packet indices.
    frames = []
    for flow in (source, arrival):
        frames.append(flow[(~flow.c2s) & (flow.len > 0) & (flow.t >= lo) & (flow.t <= high)]
                      .drop_duplicates(["seq", "len"])[["seq", "len", "t"]])
    matched = frames[0].merge(frames[1], on=["seq", "len"], suffixes=("_source", "_arrival"))
    output["matched_packets"] = len(matched)
    if len(matched):
        output["path_delay_ms_p01_p50_p99"] = list(map(float, np.quantile(
            (matched.t_arrival - matched.t_source) * 1000, [.01, .5, .99])))
    return output


def main():
    for name in ARMS:
        root = ROOT / f"{name}_20261027"
        rows = []
        for run in sorted((root / "redirect").glob("h2_r*")):
            if not (run / "meta.json").exists():
                continue
            rep = int(run.name.split("_r")[1])
            control = root / "control" / f"h2_r{2*rep-1}"
            repeat = root / "control" / f"h2_r{2*rep}"
            if not (repeat / "meta.json").exists():
                continue
            primary = analyse(run, control)
            offset = redirection(run, "h2")
            if offset is None:
                rows.append({"rep": rep, "primary": primary, "error": "No completed handover"})
                continue
            a, b, c = [window(p, "h2", offset, 20) for p in (run, control, repeat)]
            rows.append({"rep": rep, "primary": primary, "primary_ks": ks(a["ipi"], b["ipi"]),
                         "repeat_control": compare(c, b), "repeat_ks": ks(c["ipi"], b["ipi"]),
                         "capture": {phase: capture_diagnostics(path, offset)
                            for phase, path in [("redirect", run), ("control", control), ("repeat", repeat)]}})
        evidence = {}
        for path in sorted(root.rglob("*")):
            if path.is_file() and path.name not in ("README.md", "comparison.json", "raw_manifest.json") and "source" not in path.parts:
                with path.open("rb") as fh:
                    evidence[str(path.relative_to(root))] = hashlib.file_digest(fh, "sha256").hexdigest()
        (root / "raw_manifest.json").write_text(json.dumps(evidence, indent=2))
        (root / "comparison.json").write_text(json.dumps({"arm": name, "rows": rows,
            "note": "Primary attacker metric unchanged; N and all failures retained; no Pi calibration claim."},
            indent=2, default=lambda value: value.item()))
        print(json.dumps({"arm": name, "replicates": [{"rep": row["rep"], "primary": row["primary"],
            "primary_ks": row.get("primary_ks"), "repeat_ks": row.get("repeat_ks")} for row in rows]},
            indent=2, default=lambda value: value.item()))


if __name__ == "__main__":
    main()
