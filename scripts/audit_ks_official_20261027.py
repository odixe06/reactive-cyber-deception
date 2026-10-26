"""Sampling audit of the complete old VM cohort; never merge with native proxy runs."""
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp

from rcd.netexp.analyze_exp1_tls import SERVER_PORT, read_flow
from scripts.audit_ks_sampling_20261027 import OUT, SELECTORS, SIZES, ecdf_d, indexed


def sample(flow,selector,offset):
    lo=float(flow.t.min())+offset
    mask=(flow.t>=lo)&(flow.t<=lo+20)
    if selector.startswith("c2s"):mask &= flow.c2s
    if selector.startswith("s2c"):mask &= ~flow.c2s
    if selector.endswith("payload"):mask &= flow.len>0
    b=flow[mask]
    return {"ipi":np.diff(b.t_ticks.to_numpy(np.int64))/flow.attrs["timestamp_resolution"],
            "legacy":np.diff(b.t.to_numpy()),"elapsed_end":b.t.to_numpy()[1:]-lo}


def main():
    groups=[];legacy_checks=[];inputs=[];max_error=0.;count=0
    with (Path("results/official/exp1_tls/rounds.csv")).open() as fh:
        old={r["run"]:r for r in csv.DictReader(fh)}
    with gzip.open(OUT/"official_window_tests.csv.gz","wt",newline="") as fh:
        writer=csv.writer(fh);writer.writerow(["group_id","window","n_a","n_b","D","D_ecdf","p_auto"])

        def emit(meta,pairs):
            nonlocal count,max_error
            gid=len(groups);ds=[];ps=[]
            for i,(a,b) in enumerate(pairs):
                result=ks_2samp(a,b,alternative="two-sided",method="auto");manual=ecdf_d(a,b)
                error=abs(result.statistic-manual);max_error=max(max_error,error);assert error<1e-12
                ds.append(float(result.statistic));ps.append(float(result.pvalue));count+=1
                writer.writerow([gid,i,len(a),len(b),result.statistic,manual,result.pvalue])
            row={**meta,"group_id":gid,"tests":len(ps),"failed":sum(p<=.1 for p in ps),
                "all_p_gt_0_10":bool(min(ps)>.1) if ps else None,"D_min":min(ds) if ds else None,
                "D_median":float(np.median(ds)) if ds else None,"D_max":max(ds) if ds else None,
                "p_min":min(ps) if ps else None,"p_median":float(np.median(ps)) if ps else None,
                "p_mean":float(np.mean(ps)) if ps else None}
            groups.append(row);return row

        for proto in ["ssh","h2","mqtt"]:
            for rep in range(1,7):
                name=f"{proto}_r{rep}";run=Path("results/official/exp1_tls")/name
                ctrl=Path("results/official/exp1_tls_ctrl")/name
                with (run/"controller/events.csv").open() as log:
                    done=next(float(r["t"]) for r in csv.DictReader(log) if r["event"]=="handover_done")
                paths=[run,ctrl]
                if rep<6:paths.append(ctrl.parent/f"{proto}_r{rep+1}")
                flows=[]
                for path in paths:
                    pcap=path/"a1.pcap";flow=read_flow(pcap,SERVER_PORT[proto]);flows.append(flow)
                    with pcap.open("rb") as raw:digest=hashlib.file_digest(raw,"sha256").hexdigest()
                    inputs.append({"path":str(pcap),"sha256":digest})
                offset=done-float(flows[0].t.min());bulk="s2c_all" if proto=="h2" else "c2s_all"
                for selector in SELECTORS:
                    samples=[sample(flow,selector,offset) for flow in flows]
                    for kind,left,right in [("redirect_control",0,1)]+([("repeat_control",2,1)] if rep<6 else []):
                        a,b=samples[left],samples[right]
                        meta={"cohort":"official_WSL_VM","arm":f"official_vm_{proto}","proto":proto,
                              "rep":rep,"point":"attacker","selector":selector,"bulk_selector":bulk,
                              "kind":kind,"ipi_a":len(a["ipi"]),"ipi_b":len(b["ipi"])}
                        for n in SIZES:
                            current=emit({**meta,"scheme":"indexed","n":n},indexed(a["ipi"],b["ipi"],n))
                            if selector==bulk and n==500 and kind=="redirect_control":
                                historical=emit({**meta,"scheme":"legacy_epoch_subtraction","n":500},indexed(a["legacy"],b["legacy"],500))
                                legacy_checks.append({"run":name,"stored_p_min":float(old[name]["ks_p_min"]),
                                    "stored_p_median":float(old[name]["ks_p_median"]),"stored_windows":int(old[name]["ks_windows"]),
                                    "current":current,"legacy_float_same_library":historical,
                                    "stored_matches_legacy":bool(np.isclose(historical["p_min"],float(old[name]["ks_p_min"]),rtol=1e-10,atol=0)),
                                    "stored_matches_integer":bool(np.isclose(current["p_min"],float(old[name]["ks_p_min"]),rtol=1e-10,atol=0))})
                        emit({**meta,"scheme":"global_20s","n":0},[(a["ipi"],b["ipi"])] if len(a["ipi"]) and len(b["ipi"]) else [])
                        pairs=[];missing=0
                        ordered=all(np.all(np.diff(s["elapsed_end"])>=0) for s in [a,b])
                        if ordered:
                            for i in range(0,len(b["ipi"])-499,500):
                                j=int(np.searchsorted(a["elapsed_end"],b["elapsed_end"][i],side="left"))
                                if j+500>len(a["ipi"]):missing+=1;continue
                                pairs.append((a["ipi"][j:j+500],b["ipi"][i:i+500]))
                        emit({**meta,"scheme":"time_aligned_500","n":500,"incomplete_windows":missing,
                              "timestamp_order_valid":bool(ordered),
                              "missing_reason":None if ordered else "nonmonotonic record timestamps; searchsorted invalid"},pairs)
                print("official paired",name,"groups",len(groups),"tests",count,flush=True)
    (OUT/"official_groups.json").write_text(json.dumps(groups,indent=2))
    fields=sorted({k for r in groups for k in r})
    with (OUT/"official_groups.csv").open("w",newline="") as fh:
        writer=csv.DictWriter(fh,fieldnames=fields);writer.writeheader();writer.writerows(groups)
    (OUT/"official_validation.json").write_text(json.dumps({"window_tests":count,"max_D_error":max_error,
        "legacy_comparison":legacy_checks,"inputs":inputs,"note":"18redirect/control pairs; repeat controls only reps1–5, no wrap. WSL VM kept separate from native. Stored official CSV remains unchanged.",
        "source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2))
    print("complete official",count,flush=True)


if __name__=="__main__":
    main()
