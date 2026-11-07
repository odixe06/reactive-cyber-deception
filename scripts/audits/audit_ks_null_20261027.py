"""Tie-aware/block permutation diagnostics; standard KS simulation under known nulls."""
import hashlib
import itertools
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, ks_2samp

from scripts.audits.audit_ks_sampling_20261027 import OUT, SEED, ecdf_d


def permutation_p(a,b,block,seed,resamples=999):
    assert len(a)==len(b) and len(a)%block==0
    n=len(a);pool=np.concatenate([a,b]);_,inverse=np.unique(pool,return_inverse=True)
    total=np.bincount(inverse);blocks=inverse.reshape(-1,block);take=n//block
    observed=ecdf_d(a,b);extreme=0;possible=math.comb(len(blocks),take)
    exact=possible<=resamples
    rng=np.random.default_rng(seed)
    assignments=itertools.combinations(range(len(blocks)),take) if exact else (
        rng.choice(len(blocks),take,replace=False) for _ in range(resamples))
    count=0
    for chosen in assignments:
        first=np.bincount(blocks[list(chosen)].ravel(),minlength=len(total))
        d=float(np.max(np.abs(np.cumsum(first)/n-np.cumsum(total-first)/n)))
        extreme+=d>=observed-1e-12;count+=1
    return {"block":block,"permutations":count,"enumerated_all_block_assignments":exact,
            "p":extreme/count if exact else (extreme+1)/(count+1),"D":observed}


def simulate_null():
    rng=np.random.default_rng(SEED+100000);n=500;repetitions=2000;rows=[]
    for rho in [-.5,0,.5,.9]:
        samples=[]
        for _ in range(2):
            eps=rng.normal(size=(repetitions,n));x=np.empty_like(eps);x[:,0]=eps[:,0]
            for i in range(1,n):x[:,i]=rho*x[:,i-1]+math.sqrt(1-rho*rho)*eps[:,i]
            samples.append(x)
        ps=ks_2samp(*samples,axis=1,alternative="two-sided",method="auto").pvalue
        failed=int(np.sum(ps<=.1));ci=binomtest(failed,repetitions).proportion_ci()
        rows.append({"marginal":"Normal(0,1) in both independent series","AR1_rho":rho,
            "replicates":repetitions,"n_each":n,"failed_at_0_10":failed,
            "empirical_false_positive":failed/repetitions,"ci95":[ci.low,ci.high]})
    a,b=[rng.integers(0,10,size=(repetitions,n)) for _ in range(2)]
    ps=ks_2samp(a,b,axis=1,alternative="two-sided",method="auto").pvalue
    failed=int(np.sum(ps<=.1));ci=binomtest(failed,repetitions).proportion_ci()
    rows.append({"marginal":"IID discrete uniform,10values; tied observations","AR1_rho":None,
        "replicates":repetitions,"n_each":n,"failed_at_0_10":failed,
        "empirical_false_positive":failed/repetitions,"ci95":[ci.low,ci.high]})
    return rows


def main():
    metadata=json.loads((OUT/"selected_windows.json").read_text())
    with np.load(OUT/"selected_windows.npz",allow_pickle=False) as z:windows=z["windows"]
    rows=[]
    for i,(meta,samples) in enumerate(zip(metadata,windows)):
        a,b=samples
        def rho(x):
            return float(np.corrcoef(x[:-1],x[1:])[0,1]) if np.std(x[:-1]) and np.std(x[1:]) else None
        row={**meta,"lag1_a":rho(a),"lag1_b":rho(b),"unique_fraction_a":len(np.unique(a))/len(a),
             "unique_fraction_b":len(np.unique(b))/len(b),"zero_fraction_a":float(np.mean(a==0)),
             "permutations":[permutation_p(a,b,block,SEED+i*4+j) for j,block in enumerate([1,5,25,100])]}
        rows.append(row)
        print("permuted",i+1,"/",len(metadata),meta["arm"],meta["rep"],meta["window"],flush=True)
    (OUT/"permutation.json").write_text(json.dumps({"note":"D is two-sided absolute ECDF distance, so permutation tail is greater-or-equal, not doubled. MC plus-one; exact enumeration when<=999block assignments. Exchangeability/stationarity are additional assumptions; no automatic replacement of primary.","seed":SEED,"rows":rows},indent=2))
    (OUT/"null_simulation.json").write_text(json.dumps({"seed":SEED+100000,"rows":simulate_null(),
        "under_IID_P_all_171_p_gt_0_10":.9**171,"under_IID_P_all_5_p_gt_0_10":.9**5,
        "note":"The joint probabilities assume independent Uniform(0,1) null p-values; NOT probabilities for the observed PCAP. Simulations do not establish the true PCAP null model.",
        "source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2))
    print("null audit complete",flush=True)


if __name__=="__main__":
    main()
