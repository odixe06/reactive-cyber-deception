"""Matched and repeat-control metrics; never invent a successful backend handover."""
import json
import numpy as np
from scipy.stats import ks_2samp
from pathlib import Path
from rcd.netexp.analyze_exp1_tls import analyse, compare, redirection, window
ROOT=Path('results/trial/exp1_tls/public_bbr_20261026')
def diagnostics(a,b):
    n=min(len(a['ipi']),len(b['ipi']))//500
    tests=[ks_2samp(a['ipi'][i*500:(i+1)*500],b['ipi'][i*500:(i+1)*500]) for i in range(n)]
    def timing(values):
        return {'samples':len(values),'fraction_le_10us':float(np.mean(values<=1e-5)),
                'quantiles_us':dict(zip(['p10','p50','p90','p99'],map(float,np.quantile(values,[.1,.5,.9,.99])*1e6))),
                'lag1_correlation':float(np.corrcoef(values[:-1],values[1:])[0,1])}
    return {'failed_windows_p_le_0_10':int(sum(t.pvalue<=.1 for t in tests)), 'windows':n,
            'D_min_median_max':list(map(float,[min(t.statistic for t in tests),np.median([t.statistic for t in tests]),max(t.statistic for t in tests)])) if tests else None,
            'test_timing':timing(a['ipi']),'reference_timing':timing(b['ipi'])}
rows=[]
for method in ['cubic','public_bbr']:
    base=ROOT/method; run=base/'redirect/h2_r1'; ctrl=base/'control/h2_r1'; repeat=base/'control/h2_r2'
    row={'method':method,'redirect':analyse(run,ctrl)}
    offset=redirection(run,'h2')
    if offset is not None:
        reference=window(ctrl,'h2',offset,20); treatment=window(run,'h2',offset,20); repeated=window(repeat,'h2',offset,20)
        row['repeat_control']=compare(repeated,reference)
        row['redirect_diagnostics']=diagnostics(treatment,reference)
        row['repeat_control_diagnostics']=diagnostics(repeated,reference)
    for phase,folder in [('control1',ctrl),('redirect',run),('control2',repeat)]:
        row[phase+'_congestion']=json.loads((folder/'congestion_control.json').read_text())
    rows.append(row)
(ROOT/'comparison.json').write_text(json.dumps({'note':'N=1 redirect/method scout, control-repeat same offset; primary KS unchanged. Null comparison if handover absent; no promotion based on isolated p-values.','methods':rows},indent=2))
for row in rows: print(json.dumps(row,indent=2))
