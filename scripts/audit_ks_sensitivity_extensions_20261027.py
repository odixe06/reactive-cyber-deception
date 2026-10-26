"""Time alignment, explicit p-value methods and deliberately coarsened diagnostics."""
import json
import math

import numpy as np
from scipy.stats import ks_2samp

from scripts.audit_ks_sampling_20261027 import OUT, ecdf_d


def summary(pairs):
    values=[]
    for a,b in pairs:
        result=ks_2samp(a,b,alternative="two-sided",method="auto")
        assert abs(result.statistic-ecdf_d(a,b))<1e-12
        values.append({"D":float(result.statistic),"p":float(result.pvalue),"n_a":len(a),"n_b":len(b)})
    return {"tests":len(values),"failed":sum(v["p"]<=.1 for v in values),
        "p_min":min(v["p"] for v in values) if values else None,"windows":values}


def main():
    manifest=json.loads((OUT/"input_manifest.json").read_text());runs=manifest["runs"];alignment=[]
    for key,redirect in runs.items():
        if redirect["phase"]!="redirect":continue
        arm,proto,rep=redirect["arm"],redirect["proto"],redirect["number"]
        offset=redirect["event"]-redirect["origin"]
        keys=[key,f"{arm}__control__{proto}_r{2*rep-1}",f"{arm}__control__{proto}_r{2*rep}"]
        samples=[]
        for k in keys:
            info=runs[k];lo=info["origin"]+offset
            with np.load(info["cache"],allow_pickle=False) as z:
                mask=(z["attacker__c2s"] if proto!="h2" else ~z["attacker__c2s"])
                mask=mask & (z["attacker__t"]>=lo)&(z["attacker__t"]<=lo+20)
                times=z["attacker__t"][mask][1:]-lo
                values=np.diff(z["attacker__ticks"][mask])/info["resolution"]
                assert np.all(np.diff(times)>=0)
                samples.append((times,values))
        for kind,left,right in [("redirect_control",0,1),("repeat_control",2,1)]:
            ta,a=samples[left];tb,b=samples[right];pairs=[];missed=0
            for i in range(0,len(b)-499,500):
                j=int(np.searchsorted(ta,tb[i],side="left"))
                if j+500>len(a):missed+=1;continue
                pairs.append((a[j:j+500],b[i:i+500]))
            coarse={}
            for name,func in [("mean",np.mean),("median",np.median)]:
                ca=func(a[:len(a)//500*500].reshape(-1,500),axis=1)
                cb=func(b[:len(b)//500*500].reshape(-1,500),axis=1)
                coarse[name]=summary([(ca,cb)]) if len(ca) and len(cb) else summary([])
            alignment.append({"arm":arm,"rep":rep,"kind":kind,"time_aligned_500":summary(pairs),
                "reference_windows":len(b)//500,"incomplete_test_windows":missed,"coarsened_block_statistic_KS":coarse})
    (OUT/"time_alignment.json").write_text(json.dumps({"note":"Time alignment keeps500rawIPIs per sample, anchors by reference-window elapsed time; no selection by p. Block mean/median KS changes observations and sample size, NOT the published raw-IPI test and not a valid rescue by itself.","rows":alignment},indent=2))

    metadata=json.loads((OUT/"selected_windows.json").read_text())
    with np.load(OUT/"selected_windows.npz",allow_pickle=False) as z:windows=z["windows"]
    methods=[]
    for meta,(a,b) in zip(metadata,windows):
        d=ecdf_d(a,b);effective_n=len(a)*len(b)/(len(a)+len(b));lam=d*math.sqrt(effective_n)
        if lam==0:asymptotic=1.
        else:
            terms=[]
            for j in range(1,10001):
                term=2*(-1)**(j-1)*math.exp(-2*j*j*lam*lam);terms.append(term)
                if abs(term)<1e-15:break
            asymptotic=min(1.,max(0.,math.fsum(terms)))
        methods.append({**meta,"n_eff":effective_n,"lambda":lam,"p_limit_series":asymptotic,
            "p_exact":float(ks_2samp(a,b,alternative="two-sided",method="exact").pvalue),
            "p_asymp":float(ks_2samp(a,b,alternative="two-sided",method="asymp").pvalue),
            "p_less":float(ks_2samp(a,b,alternative="less",method="exact").pvalue),
            "p_greater":float(ks_2samp(a,b,alternative="greater",method="exact").pvalue)})
    a=np.arange(500,dtype=float)
    for k in range(1,501):
        test=ks_2samp(a,a+k,alternative="two-sided",method="exact")
        if test.pvalue<=.1:
            critical={"n_each":500,"critical_D_at_nominal_0_10":float(test.statistic),
                "finite_continuous_IID_rejection_probability":float(test.pvalue),
                "P_all_171_pass_if_independent":float((1-test.pvalue)**171)};break
    constant=np.ones(500);alternating=np.tile([.5,1.5],250)
    toy=ks_2samp(constant,alternating,alternative="two-sided",method="exact")
    (OUT/"p_methods.json").write_text(json.dumps({"note":"One-sided tests detect only the prechosen direction; selecting whichever p is larger is invalid. Two-sided D uses n_eff=n*m/(n+m); SciPy exact is not the simple limiting series. All primary p-values unchanged.",
        "rows":methods,"finite_grid_calibration":critical,
        "same_mean_median_different_distribution":{"mean_a":float(constant.mean()),"mean_b":float(alternating.mean()),
            "median_a":float(np.median(constant)),"median_b":float(np.median(alternating)),
            "D":float(toy.statistic),"p":float(toy.pvalue),"n_each":500}},indent=2))
    print("sensitivity extensions complete",critical,flush=True)


if __name__=="__main__":
    main()
