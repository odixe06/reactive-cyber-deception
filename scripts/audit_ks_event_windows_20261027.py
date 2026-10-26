"""Event anchors and every post-window; official VM is a separate cohort."""
import csv
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp

from scripts.audit_ks_sampling_20261027 import OUT, before_after, ecdf_d, selected
from scripts.prepare_ks_sampling_20261027 import arrays
from rcd.netexp.analyze_exp1_tls import SERVER_PORT, read_flow


def events(run):
    with (run/"controller/events.csv").open() as fh:rows=list(csv.DictReader(fh))
    return {event:next((float(r["t"]) for r in rows if r["event"]==event),None)
            for event in ["alert","handover_done"]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--official-only",action="store_true",help="retain completed native results, refresh restored official cohort")
    args=parser.parse_args()
    manifest=json.loads((OUT/"input_manifest.json").read_text());groups=[];tests=[];availability=[]
    if args.official_only:
        groups=[r for r in json.loads((OUT/"event_groups.json").read_text()) if r["cohort"]=="native_proxy"]
        ids={r["group_id"] for r in groups}
        assert ids==set(range(len(groups)))
        tests=[r for r in json.loads((OUT/"event_tests.json").read_text()) if r["group_id"] in ids]

    def emit(meta,pairs):
        gid=len(groups);ds=[];ps=[]
        for i,(a,b) in enumerate(pairs):
            result=ks_2samp(a,b,alternative="two-sided",method="exact")
            manual=ecdf_d(a,b);assert abs(result.statistic-manual)<1e-12
            ds.append(float(result.statistic));ps.append(float(result.pvalue))
            tests.append({"group_id":gid,"window":i,"D":ds[-1],"D_ecdf":manual,"p_exact":ps[-1]})
        groups.append({**meta,"group_id":gid,"tests":len(ps),"failed":sum(p<=.1 for p in ps),
            "all_p_gt_0_10":bool(min(ps)>.1) if ps else None,"p_min":min(ps) if ps else None,
            "p_median":float(np.median(ps)) if ps else None,"D_median":float(np.median(ds)) if ds else None,
            "D_max":max(ds) if ds else None})

    def analyse(info,data,alert,done,cohort):
        bulk="s2c_all" if info["proto"]=="h2" else "c2s_all"
        for selector in [bulk,"both_all"]:
            mask=np.ones(len(data["t"]),bool)
            if selector=="c2s_all":mask &= data["c2s"]
            if selector=="s2c_all":mask &= ~data["c2s"]
            times=data["t"][mask];ticks=data["ticks"][mask];ipi=np.diff(ticks)/info["resolution"]
            touched=(times[:-1]<=done)&(times[1:]>=alert)
            common={"cohort":cohort,"run":info["run"],"arm":info["arm"],"proto":info["proto"],
                "phase":info["phase"],"selector":selector,"bulk_selector":bulk,
                "alert_from_first_s":alert-info["origin"],"done_from_first_s":done-info["origin"],
                "transition_s":done-alert,"transition_touching_IPIs":int(touched.sum()),
                "transition_max_IPI_ms":float(ipi[touched].max()*1000) if touched.any() else None,
                "negative_IPIs":int((ipi<0).sum()),"control_done_is_placebo":info["phase"]=="control"}
            for n in [250,500]:
                for anchor,name in [(alert,"around_alert"),(done,"around_done")]:
                    pair,nb,na=before_after(data,selector,anchor,n,info["resolution"])
                    emit({**common,"scheme":name,"n":n,"packets_before":nb,"packets_after":na},[pair] if pair else [])
                post=selected(data,selector,done,done+20)
                after=np.diff(post)/info["resolution"]
                for anchor,name in [(alert,"pre_alert"),(done,"pre_done")]:
                    before=ticks[times<anchor]
                    ref=np.diff(before[-n-1:])/info["resolution"] if len(before)>=n+1 else None
                    pairs=[(ref,after[i:i+n]) for i in range(0,len(after)-n+1,n)] if ref is not None else []
                    emit({**common,"scheme":f"fixed_{name}_all_post","n":n,
                          "packets_before":len(before),"packets_after":len(post)},pairs)
                    if name=="pre_alert":
                        pair=(ref,after[:n]) if ref is not None and len(after)>=n else None
                        emit({**common,"scheme":"pre_alert_post_done_transition_separated","n":n,
                              "packets_before":len(before),"packets_after":len(post)},[pair] if pair else [])

    for key,info in ([] if args.official_only else manifest["runs"].items()):
        e=events(Path(info["run"]));rep=info["number"] if info["phase"]=="redirect" else (info["number"]+1)//2
        treatment=manifest["runs"][f'{info["arm"]}__redirect__{info["proto"]}_r{rep}']
        te=events(Path(treatment["run"]));duration=te["handover_done"]-te["alert"]
        with np.load(info["cache"],allow_pickle=False) as z:data={k:z[f"attacker__{k}"] for k in ["t","ticks","c2s","length"]}
        analyse(info,data,e["alert"],e["handover_done"] if info["phase"]=="redirect" else e["alert"]+duration,"native_proxy")
        print("event audit",key,flush=True)
    # Available official captures are read without merging this WSL cohort into native trials.
    for proto in ["ssh","h2","mqtt"]:
        for rep in range(1,7):
            treatment=Path("results/official/exp1_tls")/f"{proto}_r{rep}"
            te=events(treatment);duration=te["handover_done"]-te["alert"]
            for phase,base in [("redirect","exp1_tls"),("control","exp1_tls_ctrl")]:
                run=Path("results/official")/base/f"{proto}_r{rep}";pcap=run/"a1.pcap"
                if not pcap.exists():
                    availability.append({"run":str(run),"available":False,"reason":"PCAP absent locally; metadata exists"});continue
                flow=read_flow(pcap,SERVER_PORT[proto]);data=arrays(flow);e=events(run)
                with pcap.open("rb") as fh:digest=hashlib.file_digest(fh,"sha256").hexdigest()
                info={"run":str(run),"arm":f"official_vm_{proto}","proto":proto,"phase":phase,
                      "origin":float(flow.t.min()),"resolution":flow.attrs["timestamp_resolution"]}
                analyse(info,data,e["alert"],te["handover_done"] if phase=="redirect" else e["alert"]+duration,"official_WSL_VM")
                availability.append({"run":str(run),"available":True,"pcap_sha256":digest})
                print("official event audit",run,flush=True)
    for name,rows in [("event_groups",groups),("event_tests",tests),("official_availability",availability)]:
        (OUT/f"{name}.json").write_text(json.dumps(rows,indent=2))
        fields=sorted({k for row in rows for k in row})
        with (OUT/f"{name}.csv").open("w",newline="") as fh:
            writer=csv.DictWriter(fh,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    print("Event groups",len(groups),"tests",len(tests),flush=True)


if __name__=="__main__":
    main()
