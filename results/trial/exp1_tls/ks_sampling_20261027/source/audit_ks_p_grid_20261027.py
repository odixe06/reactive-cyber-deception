"""Conditional compatibility of rounded Table2 p-values with equal-size single tests."""
import csv
import gzip
import hashlib
import json
import warnings
from pathlib import Path

import numpy as np
import scipy
from scipy.special import kolmogorov
from scipy.stats import ks_2samp

from scripts.audit_ks_sampling_20261027 import OUT


def main():
    rows=[];warnings_count=0
    with gzip.open(OUT/"p_grid.csv.gz","wt",newline="") as fh:
        writer=csv.writer(fh);writer.writerow(["n_each","method_requested","D","p","warnings"])
        for n in [250,499,500]:
            a=np.arange(n)
            for method in ["exact","asymp","limiting"]:
                values=[]
                for k in range(1,n+1):
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        if method=="limiting":d=k/n;p=float(kolmogorov(d*np.sqrt(n/2)))
                        else:
                            result=ks_2samp(a,a+k,alternative="two-sided",method=method)
                            d=float(result.statistic);p=float(result.pvalue)
                    warning=" | ".join(str(w.message) for w in caught);warnings_count+=bool(caught)
                    row={"D":d,"p":p,"warnings":warning};values.append(row)
                    writer.writerow([n,method,d,p,warning])
                for target in [.11,.14,.18]:
                    near=min(values,key=lambda v:abs(v["p"]-target))
                    hits=[v for v in values if round(v["p"],2)==target]
                    rows.append({"n_each":n,"method":method,"paper_rounded_p":target,
                        "rounding_compatible":bool(hits),"nearest":near,"matches":hits})
    (OUT/"p_grid_compatibility.json").write_text(json.dumps({"scipy":scipy.__version__,
        "note":"Conditional on ONE two-sided KS test, equal sample sizes, no p aggregation and rounding to two decimals. Not proof of authors method or paper error. Unequal samples, aggregation, other alternatives or numerics break the restriction. Requested exact may fall back; warnings retained for every point.",
        "source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "warnings_count":warnings_count,"rows":rows},indent=2))
    print("p grid complete",len(rows),"summaries; warnings",warnings_count,flush=True)


if __name__=="__main__":
    main()
