"""Retain primary KS and controls, plus packetization/host cost diagnostics."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from rcd.netexp.analyze_exp1_tls import analyse, compare, read_flow, redirection, window
from scripts.run_mqtt_nodelay_20261027 import ARMS, ROOT
from scripts.summarize_packet_pacing_20261027 import diagnostics, ks


def packetization(run, offset):
    data = read_flow(run / "a1.pcap", 1883)
    lo = data.t.min() + offset
    bulk = data[data.c2s & (data.len > 0) & (data.t >= lo) & (data.t <= lo+20)]
    intervals = np.diff(bulk.t_ticks.to_numpy(np.int64)) / data.attrs["timestamp_resolution"]
    return {**diagnostics(intervals), "payload_lengths": {str(k): int(v) for k, v in bulk.len.value_counts().items()},
            "fraction_len_1026": float(np.mean(bulk.len == 1026)),
            "fraction_len_1448": float(np.mean(bulk.len == 1448))}


def main():
    for name in ARMS:
        root = ROOT / f"{name}_20261027"
        rows = []
        for run in sorted((root / "redirect").glob("mqtt_r*")):
            if not (run / "meta.json").exists():
                continue
            rep = int(run.name.split("_r")[1])
            control, repeat = [root / "control" / f"mqtt_r{n}" for n in (2*rep-1, 2*rep)]
            if not (repeat / "meta.json").exists():
                continue
            offset = redirection(run, "mqtt")
            primary = analyse(run, control)
            if offset is None:
                rows.append({"rep": rep, "primary": primary})
                continue
            a, b, c = [window(p, "mqtt", offset, 20) for p in (run, control, repeat)]
            rows.append({"rep": rep, "primary": primary, "primary_ks": ks(a["ipi"], b["ipi"]),
                "repeat_control": compare(c, b), "repeat_ks": ks(c["ipi"], b["ipi"]),
                "packetization": {phase: packetization(path, offset) for phase, path in
                    [("redirect", run), ("control", control), ("repeat", repeat)]},
                "host_cpu_mean": {phase: float(pd.read_csv(path/"host_samples.csv").host_cpu_pct.mean())
                    for phase,path in [("redirect",run),("control",control),("repeat",repeat)]}})
        hashes = {}
        for path in sorted(root.rglob("*")):
            if path.is_file() and "source" not in path.parts and path.name not in ("README.md", "comparison.json", "raw_manifest.json"):
                with path.open("rb") as fh:
                    hashes[str(path.relative_to(root))] = hashlib.file_digest(fh, "sha256").hexdigest()
        (root / "raw_manifest.json").write_text(json.dumps(hashes, indent=2))
        result = {"arm": name, "rows": rows, "note": "Primary unchanged; socket option changes segmentation and number of IPI windows, report all N. No official selection from isolated pass."}
        (root / "comparison.json").write_text(json.dumps(result, indent=2, default=lambda x:x.item()))
        print(json.dumps(result, indent=2, default=lambda x:x.item()), flush=True)


if __name__ == "__main__":
    main()
