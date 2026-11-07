"""PCAP record order vs chronological timestamps; retain all packets and ties."""
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp

from rcd.netexp.analyze_exp1_tls import SERVER_PORT, read_flow
from scripts.audits.audit_ks_sampling_20261027 import OUT
from scripts.audits.prepare_ks_sampling_20261027 import arrays


def ipi(data,selector,origin,offset,resolution,chronological):
    mask=(data["t"]>=origin+offset)&(data["t"]<=origin+offset+20)
    if selector=="c2s_all":mask &= data["c2s"]
    if selector=="s2c_all":mask &= ~data["c2s"]
    if selector=="both_payload":mask &= data["length"]>0
    ticks=data["ticks"][mask]
    if chronological:ticks=np.sort(ticks,kind="stable")
    return np.diff(ticks)/resolution


def score(a,b,n):
    tests=[ks_2samp(a[i:i+n],b[i:i+n],alternative="two-sided",method="exact")
           for i in range(0,min(len(a),len(b))-n+1,n)]
    return {"tests":len(tests),"failed":int(sum(t.pvalue<=.1 for t in tests)),
            "p_min":float(min(t.pvalue for t in tests)) if tests else None,
            "D":[float(t.statistic) for t in tests],"p":[float(t.pvalue) for t in tests]}


def main():
    manifest=json.loads((OUT/"input_manifest.json").read_text());runs=manifest["runs"]
    rows=[];quality=[];cases=[]
    for key,run in runs.items():
        if run["phase"]!="redirect":continue
        rep,proto,arm=run["number"],run["proto"],run["arm"]
        keys=[key,f"{arm}__control__{proto}_r{2*rep-1}",f"{arm}__control__{proto}_r{2*rep}"]
        data=[]
        for k in keys:
            info=runs[k]
            with np.load(info["cache"],allow_pickle=False) as z:point={v:z[f"attacker__{v}"] for v in ["t","ticks","c2s","length"]}
            data.append((info,point))
        cases.append((arm,proto,rep,run["event"]-run["origin"],data))
    for proto in ["ssh","h2","mqtt"]:
        for rep in range(1,7):
            data=[];roots=[Path("results/official/exp1_tls")/f"{proto}_r{rep}",Path("results/official/exp1_tls_ctrl")/f"{proto}_r{rep}"]
            if rep<6:roots.append(Path("results/official/exp1_tls_ctrl")/f"{proto}_r{rep+1}")
            for path in roots:
                flow=read_flow(path/"a1.pcap",SERVER_PORT[proto]);data.append(({"run":str(path),
                    "origin":float(flow.t.min()),"resolution":flow.attrs["timestamp_resolution"]},arrays(flow)))
            with (roots[0]/"controller/events.csv").open() as fh:done=next(float(r["t"]) for r in csv.DictReader(fh) if r["event"]=="handover_done")
            cases.append((f"official_vm_{proto}",proto,rep,done-data[0][0]["origin"],data))
    seen=set()
    for arm,proto,rep,offset,data in cases:
        bulk="s2c_all" if proto=="h2" else "c2s_all"
        for selector in [bulk,"both_all","both_payload"]:
            samples=[]
            for info,point in data:
                original=ipi(point,selector,info["origin"],offset,info["resolution"],False)
                ordered=ipi(point,selector,info["origin"],offset,info["resolution"],True)
                assert len(original)==len(ordered)
                assert np.all(ordered>=0)
                samples.append((original,ordered))
                key=(info["run"],selector,offset)
                if key not in seen:
                    seen.add(key);negative=original[original<0]
                    quality.append({"run":info["run"],"selector":selector,"post_ipis":len(original),
                        "negative_ipis":len(negative),"min_negative_us":float(negative.min()*1e6) if len(negative) else None,
                        "max_negative_us":float(negative.max()*1e6) if len(negative) else None,
                        "bulk_selector":bulk,"offset":offset})
            for kind,left,right in [("redirect_control",0,1)]+([("repeat_control",2,1)] if len(data)>2 else []):
                for n in [250,500]:
                    before=score(samples[left][0],samples[right][0],n);after=score(samples[left][1],samples[right][1],n)
                    assert before["tests"]==after["tests"]
                    rows.append({"arm":arm,"proto":proto,"rep":rep,"kind":kind,"selector":selector,
                        "bulk_selector":bulk,"n":n,"record_order":before,"chronological":after,
                        "decision_flips":sum((a>.1)!=(b>.1) for a,b in zip(before["p"],after["p"]))})
        print("time-order",arm,rep,flush=True)
    (OUT/"time_order.json").write_text(json.dumps({"note":"Timestamp sorting keeps all packets/ties and removes negative IPI by definition; it does not prove timestamp accuracy or repair the capture source. Primary bulk chronology checked separately; no official changes.","quality":quality,"rows":rows},indent=2))


if __name__=="__main__":
    main()
