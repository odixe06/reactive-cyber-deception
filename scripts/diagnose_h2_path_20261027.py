"""Supplemental source/path decomposition on immutable H2 captures, no new traffic."""
import json
from pathlib import Path

import numpy as np

from rcd.netexp.analyze_exp1_tls import read_flow
from scripts.run_packet_pacing_trials_20261027 import ARMS, ROOT
from scripts.summarize_packet_pacing_20261027 import diagnostics, ks


def local_tests(values):
    # Adjacent blocks diagnose time variation; not independent replications.
    count = len(values) // 1000
    a = np.concatenate([values[i*1000:i*1000+500] for i in range(count)]) if count else values[:0]
    b = np.concatenate([values[i*1000+500:(i+1)*1000] for i in range(count)]) if count else values[:0]
    return ks(a, b)


def main():
    results = []
    for name in ARMS:
        root = ROOT / f"{name}_20261027"
        offset = json.loads((root / "comparison.json").read_text())["rows"][0]["primary"]["r_s"]
        phases = {}
        for label, run in [("control",root/"control/h2_r1"), ("redirect",root/"redirect/h2_r1"),
                           ("repeat",root/"control/h2_r2")]:
            flows = {k: read_flow(run/p,8443) for k,p in [("arrival","a1.pcap"),("source","front.pcap")]}
            lo = flows["arrival"].t.min() + offset
            windows = {}
            for k,flow in flows.items():
                b=flow[(~flow.c2s)&(flow.t>=lo)&(flow.t<=lo+20)]
                windows[k]=np.diff(b.t_ticks.to_numpy(np.int64))/flow.attrs["timestamp_resolution"]
            a = flows["arrival"]
            a = a[(~a.c2s)&(a.len>0)&(a.t>=lo)&(a.t<=lo+20)].drop_duplicates(["seq","len"])
            s = flows["source"]
            s = s[(~s.c2s)&(s.len>0)].drop_duplicates(["seq","len"])
            matched = a[["seq","len","t_ticks"]].merge(s[["seq","len","t_ticks"]],
                on=["seq","len"],suffixes=("_arrival","_source"),sort=False).sort_values("t_ticks_arrival")
            resolution=flows["arrival"].attrs["timestamp_resolution"]
            assert resolution==flows["source"].attrs["timestamp_resolution"]
            delay=(matched.t_ticks_arrival-matched.t_ticks_source).to_numpy(np.int64)/resolution
            source_ipi=np.diff(matched.t_ticks_source.to_numpy(np.int64))/resolution
            arrival_ipi=np.diff(matched.t_ticks_arrival.to_numpy(np.int64))/resolution
            residual=np.diff(delay)
            covariance=float(np.mean((source_ipi-source_ipi.mean())*(residual-residual.mean())))
            phases[label]={"ipi":windows,"report":{"matched_payload_packets":len(matched),
                "matched_fraction":len(matched)/len(a), "source_local_adjacent":local_tests(windows["source"]),
                "arrival_local_adjacent":local_tests(windows["arrival"]),
                "same_packets_source_vs_arrival":ks(source_ipi,arrival_ipi),
                "same_packets_source":diagnostics(source_ipi), "same_packets_arrival":diagnostics(arrival_ipi),
                "path_delay_us_p01_p50_p99":list(map(float,np.quantile(delay,[.01,.5,.99])*1e6)),
                "variance_seconds_squared":{"source":float(np.var(source_ipi)),"arrival":float(np.var(arrival_ipi)),
                    "path_increment":float(np.var(residual)),"twice_covariance":2*covariance,
                    "identity_error":float(np.var(arrival_ipi)-np.var(source_ipi)-np.var(residual)-2*covariance)}}}
        results.append({"arm":name,"source_primary":ks(phases["redirect"]["ipi"]["source"],phases["control"]["ipi"]["source"]),
            "source_repeat":ks(phases["repeat"]["ipi"]["source"],phases["control"]["ipi"]["source"]),
            "phases":{k:v["report"] for k,v in phases.items()}})
    out=ROOT/"path_decomposition_20261027"
    out.mkdir(parents=True,exist_ok=True)
    (out/"decomposition.json").write_text(json.dumps({"note":"Supplemental, r_s rounded to 10ms; same payload packets matched by seq/length; source/path dependence retained; no primary changes or causal claim from variance alone.","arms":results},indent=2,default=lambda x:x.item()))
    for row in results:
        print(row["arm"],row["source_primary"],row["source_repeat"],flush=True)


if __name__=="__main__":
    main()
