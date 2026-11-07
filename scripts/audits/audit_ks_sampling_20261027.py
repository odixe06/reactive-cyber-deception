"""Audit sampling definitions without changing the official attacker KS metric."""
import csv
import gzip
import hashlib
import inspect
import json
import platform
import warnings
from functools import lru_cache
from pathlib import Path

import numpy as np
import scipy
from scipy.stats import ks_2samp

from scripts.audits.prepare_ks_sampling_20261027 import OUT

SELECTORS = ["c2s_all", "s2c_all", "c2s_payload", "s2c_payload", "both_all", "both_payload"]
SIZES = [250,499,500,1000]
SEED = 20261027


def ecdf_d(a,b):
    a,b=np.sort(a),np.sort(b)
    x=np.unique(np.concatenate([a,b]))
    return float(np.max(np.abs(np.searchsorted(a,x,side="right")/len(a)-np.searchsorted(b,x,side="right")/len(b))))


def selected(data,selector,lo=None,hi=None):
    mask=np.ones(len(data["t"]),bool)
    if selector.startswith("c2s"):mask &= data["c2s"]
    if selector.startswith("s2c"):mask &= ~data["c2s"]
    if selector.endswith("payload"):mask &= data["length"]>0
    if lo is not None:mask &= data["t"]>=lo
    if hi is not None:mask &= data["t"]<=hi
    return data["ticks"][mask]


def before_after(data,selector,lo,n,resolution):
    times=selected(data,selector)
    absolute=data["t"]
    # Select by the same selector, then divide at the event without a crossing IPI.
    mask=np.ones(len(absolute),bool)
    if selector.startswith("c2s"):mask &= data["c2s"]
    if selector.startswith("s2c"):mask &= ~data["c2s"]
    if selector.endswith("payload"):mask &= data["length"]>0
    absolute=absolute[mask]
    left,right=times[absolute<lo],times[absolute>=lo]
    if len(left)<n+1 or len(right)<n+1:
        return None,len(left),len(right)
    return (np.diff(left[-n-1:])/resolution,np.diff(right[:n+1])/resolution),len(left),len(right)


def indexed(a,b,n,step=None):
    return [(a[i:i+n],b[i:i+n]) for i in range(0,min(len(a),len(b))-n+1,step or n)]


def main():
    manifest=json.loads((OUT/"input_manifest.json").read_text());runs=manifest["runs"]
    rng=np.random.default_rng(SEED);groups=[];selected_windows=[];selected_meta=[]
    primary_checks=[];max_error=0.;tests_count=0

    @lru_cache(maxsize=30)
    def load(key):
        with np.load(runs[key]["cache"],allow_pickle=False) as z:
            return {point:{field:z[f"{point}__{field}"] for field in ("t","ticks","c2s","length")}
                    for point in runs[key]["points"]}

    with gzip.open(OUT/"window_tests.csv.gz","wt",newline="") as fh:
        writer=csv.writer(fh)
        writer.writerow(["group_id","window","n_a","n_b","D","D_ecdf","p_auto","p_exact","p_asymp","warning"])

        def emit(meta,pairs):
            nonlocal max_error,tests_count
            gid=len(groups);ds=[];ps=[];asymps=[];warning_count=0
            retained={0,len(pairs)//2,len(pairs)-1}
            for i,(a,b) in enumerate(pairs):
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    result=ks_2samp(a,b,alternative="two-sided",method="auto")
                    manual=ecdf_d(a,b)
                    exact=asymp=None
                    is_primary=meta["scheme"]=="indexed" and meta["n"]==500 and meta["selector"]==meta["bulk_selector"]
                    if is_primary:
                        exact=ks_2samp(a,b,alternative="two-sided",method="exact").pvalue
                        asymp=ks_2samp(a,b,alternative="two-sided",method="asymp").pvalue
                        assert np.isclose(result.pvalue,exact,rtol=1e-12,atol=0)
                        asymps.append(float(asymp))
                error=abs(result.statistic-manual);max_error=max(max_error,error)
                assert error<1e-12,(gid,i,error)
                ds.append(float(result.statistic));ps.append(float(result.pvalue));tests_count+=1
                warning_count+=bool(caught)
                writer.writerow([gid,i,len(a),len(b),result.statistic,manual,result.pvalue,exact,asymp,
                                 " | ".join(str(w.message) for w in caught)])
                if is_primary and meta["point"]=="attacker" and i in retained:
                    selected_windows.append(np.stack([a,b]));selected_meta.append({**meta,"group_id":gid,"window":i,
                        "D":float(result.statistic),"p_auto":float(result.pvalue),"p_asymp":float(asymp)})
            row={**meta,"group_id":gid,"tests":len(ps),"failed":sum(p<=.1 for p in ps),
                 "all_p_gt_0_10":bool(min(ps)>.1) if ps else None,"D_min":min(ds) if ds else None,
                 "D_median":float(np.median(ds)) if ds else None,"D_max":max(ds) if ds else None,
                 "p_min":min(ps) if ps else None,"p_median":float(np.median(ps)) if ps else None,
                 "p_mean":float(np.mean(ps)) if ps else None,"warnings":warning_count,
                 "asymp_failed":sum(p<=.1 for p in asymps) if asymps else None}
            groups.append(row)
            return row

        for key,redirect in runs.items():
            if redirect["phase"]!="redirect":continue
            arm,proto,rep=redirect["arm"],redirect["proto"],redirect["number"]
            keys=[key,f"{arm}__control__{proto}_r{2*rep-1}",f"{arm}__control__{proto}_r{2*rep}"]
            offset=redirect["event"]-redirect["origin"]
            bulk="s2c_all" if proto=="h2" else "c2s_all"
            for point in ["attacker","frontend","server_union","victim_only","honey_only"]:
                selectors=SELECTORS if point=="attacker" else [bulk]
                for selector in selectors:
                    ipis=[]
                    for runkey in keys:
                        info=runs[runkey];lo=info["origin"]+offset
                        ts=selected(load(runkey)[point],selector,lo,lo+20)
                        ipis.append(np.diff(ts)/info["resolution"])
                    for kind,left,right in [("redirect_control",0,1),("repeat_control",2,1)]:
                        a,b=ipis[left],ipis[right]
                        base={"arm":arm,"proto":proto,"rep":rep,"kind":kind,"point":point,
                              "selector":selector,"bulk_selector":bulk,"ipi_a":len(a),"ipi_b":len(b)}
                        for n in SIZES if point=="attacker" else [500]:
                            row=emit({**base,"scheme":"indexed","n":n},indexed(a,b,n))
                            if point=="attacker" and selector==bulk and n==500:
                                original=json.loads((Path(redirect["run"]).parents[1]/"comparison.json").read_text())
                                old=next(x for x in original["rows"] if x["rep"]==rep)
                                expected=old["primary"] if kind=="redirect_control" else old["repeat_control"]
                                expected_n=expected["ks_windows"]
                                assert row["tests"]==expected_n,(key,kind,row["tests"],expected_n)
                                assert np.isclose(row["p_min"],expected["ks_p_min"],rtol=1e-12,atol=0),(key,kind)
                                primary_checks.append({"arm":arm,"rep":rep,"kind":kind,"matched":True})
                        if point=="attacker":
                            emit({**base,"scheme":"overlap_step250","n":500},indexed(a,b,500,250))
                            emit({**base,"scheme":"global_20s","n":0},[(a,b)] if len(a) and len(b) else [])
                            random_pairs=[(rng.choice(a,500,replace=False),rng.choice(b,500,replace=False))
                                          for _ in range(10)] if min(len(a),len(b))>=500 else []
                            emit({**base,"scheme":"uniform_draws","n":500},random_pairs)
                    # Within-flow tests keep each control as a separate placebo.
                    for phase,runkey,values in zip(["redirect","control","repeat"],keys,ipis):
                        local={"arm":arm,"proto":proto,"rep":rep,"kind":phase,"point":point,
                               "selector":selector,"bulk_selector":bulk,"ipi_a":len(values),"ipi_b":len(values)}
                        for n in SIZES if point=="attacker" else [500]:
                            info=runs[runkey]
                            pair,n_before,n_after=before_after(load(runkey)[point],selector,info["origin"]+offset,n,info["resolution"])
                            emit({**local,"scheme":"event_before_after","n":n,"packets_before":n_before,"packets_after":n_after},[pair] if pair else [])
                        if point=="attacker":
                            for name,step in [("adjacent_rolling",500),("adjacent_disjoint",1000)]:
                                pairs=[(values[i:i+500],values[i+500:i+1000]) for i in range(0,len(values)-999,step)]
                                emit({**local,"scheme":name,"n":500},pairs)
            print("audited",arm,rep,"groups",len(groups),"tests",tests_count,flush=True)
    np.savez(OUT/"selected_windows.npz",windows=np.stack(selected_windows))
    (OUT/"selected_windows.json").write_text(json.dumps(selected_meta,indent=2))
    (OUT/"groups.json").write_text(json.dumps(groups,indent=2))
    fields=sorted({k for row in groups for k in row})
    with (OUT/"groups.csv").open("w",newline="") as fh:
        writer=csv.DictWriter(fh,fieldnames=fields);writer.writeheader();writer.writerows(groups)
    src=Path(inspect.getsourcefile(inspect.unwrap(ks_2samp)))
    (OUT/"validation.json").write_text(json.dumps({"scipy":scipy.__version__,"numpy":np.__version__,
        "python":platform.python_version(),"signature":str(inspect.signature(ks_2samp)),
        "scipy_source_sha256":hashlib.sha256(src.read_bytes()).hexdigest(),
        "audit_source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "seed":SEED,"window_tests":tests_count,"groups":len(groups),"max_D_error":max_error,
        "primary_checks":primary_checks,"note":"No changes to primary metric or official results."},indent=2))
    print("complete",tests_count,"max D error",max_error,flush=True)


if __name__=="__main__":
    main()
