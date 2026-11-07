"""Prespecified KS definitions on a fresh cohort, with placebos and null sensitivity."""
import csv
import hashlib
import json
import shutil
import warnings
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp

from rcd.netexp.analyze_exp1_tls import analyse, compare, read_flow, redirection, window
from scripts.audits.audit_ks_sampling_20261027 import ecdf_d
from scripts.audits.audit_ks_null_20261027 import permutation_p
from scripts.audits.run_h2_calibration_20261027 import ARMS, OUT
from scripts.audits.summarize_packet_pacing_20261027 import capture_diagnostics


def requested_exact(a,b):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        result=ks_2samp(a,b,method='exact',alternative='two-sided')
    messages=[str(w.message) for w in caught]
    return result,{'actual_method':'asymp' if any('Switching to method=asymp' in s for s in messages) else 'exact',
                   'numerical_warnings':json.dumps(messages)}


def main():
    tests=[];groups=[];dependence=[];permutations=[];rounds=[];hashes={};serial=0

    def emit(meta,pairs):
        local=[]
        for i,(a,b) in enumerate(pairs):
            result,method=requested_exact(a,b)
            asymp=ks_2samp(a,b,method='asymp',alternative='two-sided')
            manual=ecdf_d(a,b)
            assert abs(manual-result.statistic)<1e-12,'Independent D mismatch'
            row={**meta,'window':i,'D':float(result.statistic),'D_ecdf':manual,
                 'p_exact_requested':float(result.pvalue),'p_asymp':float(asymp.pvalue),**method}
            tests.append(row);local.append(row)
        groups.append({**meta,'tests':len(local),'failed':sum(r['p_exact_requested']<=.1 for r in local),
            'exact_fallbacks':sum(r['actual_method']=='asymp' for r in local),
            'p_min':min(r['p_exact_requested'] for r in local) if local else None,
            'D_median':float(np.median([r['D'] for r in local])) if local else None,
            'all_p_gt_0_10':all(r['p_exact_requested']>.1 for r in local) if local else None,
            'missing_reason':None if local else 'Insufficient N+1 packets'})

    for arm in ARMS:
        for rep in [1,2,3]:
            paths={'redirect':OUT/arm/f'redirect/h2_r{rep}','control':OUT/arm/f'control/h2_r{2*rep-1}',
                   'repeat':OUT/arm/f'control/h2_r{2*rep}'}
            assert all((p/'complete.json').exists() for p in paths.values()),(arm,rep,'Incomplete cohort')
            offset=redirection(paths['redirect'],'h2');assert offset is not None
            events=list(csv.DictReader((paths['redirect']/'controller/events.csv').open()))
            redirect_origin=float(read_flow(paths['redirect']/'a1.pcap',8443).t.min())
            alert_offset=next(float(r['t']) for r in events if r['event']=='alert')-redirect_origin
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always')
                primary=analyse(paths['redirect'],paths['control'])
                a,b,c=[window(p,'h2',offset,20) for p in paths.values()]
                repeat=compare(c,b)
            rounds.append({'arm':arm,'rep':rep,'primary':primary,'repeat_control':repeat,
                'primary_repeat_runtime_warnings':[str(w.message) for w in caught],
                'capture':{phase:capture_diagnostics(p,offset) for phase,p in paths.items()}})
            for tap in ['a1','front']:
                post={}
                for phase,path in paths.items():
                    flow=read_flow(path/(tap+'.pcap'),8443)
                    origin=float(read_flow(path/'a1.pcap',8443).t.min())
                    bulk=flow[~flow.c2s];ticks=bulk.t_ticks.to_numpy(np.int64);times=bulk.t.to_numpy()
                    assert np.all(np.diff(ticks)>=0),(path,tap,'Timestamp inversion')
                    lo=origin+offset
                    after=ticks[(times>=lo)&(times<=lo+20)]
                    post[phase]=np.diff(after)
                    x=post[phase].astype(float)
                    dependence.append({'arm':arm,'rep':rep,'tap':tap,'phase':phase,'samples':len(x),
                        'zero_fraction':float(np.mean(x==0)),'unique_fraction':len(np.unique(x))/len(x),
                        'acf':{str(lag):float(np.corrcoef(x[:-lag],x[lag:])[0,1]) if np.std(x[:-lag]) and np.std(x[lag:]) else None
                               for lag in [1,5,25,100]}})
                    base={'arm':arm,'rep':rep,'tap':tap,'phase_or_pair':phase}
                    for n in [250,500]:
                        for name,anchor in [('alert',origin+alert_offset),('completion',lo)]:
                            before=ticks[times<anchor];after_anchor=ticks[times>=anchor]
                            pairs=[(np.diff(before[-n-1:]),np.diff(after_anchor[:n+1]))] if min(len(before),len(after_anchor))>=n+1 else []
                            emit({**base,'method':'nearest_'+name,'n':n},pairs)
                        before=ticks[times<origin+alert_offset]
                        pairs=[(np.diff(before[-n-1:]),post[phase][i:i+n])
                            for i in range(0,len(post[phase])-n+1,n)] if len(before)>=n+1 else []
                        emit({**base,'method':'fixed_pre_alert_all_post','n':n},pairs)
                    pairs=[(post[phase][i:i+500],post[phase][i+500:i+1000])
                        for i in range(0,len(post[phase])-999,1000)]
                    emit({**base,'method':'adjacent_disjoint','n':500},pairs)
                    p=path/(tap+'.pcap')
                    with p.open('rb') as fh:hashes[str(p)]=hashlib.file_digest(fh,'sha256').hexdigest()
                for first,second,pair in [('redirect','control','redirect_control'),('repeat','control','repeat_control')]:
                    a,b=post[first],post[second]
                    for n in [250,499,500,1000]:
                        pairs=[(a[i:i+n],b[i:i+n]) for i in range(0,min(len(a),len(b))-n+1,n)]
                        emit({'arm':arm,'rep':rep,'tap':tap,'phase_or_pair':pair,'method':'indexed','n':n},pairs)
                        if n!=500:continue
                        for index in sorted({0,len(pairs)//2,len(pairs)-1}):
                            if index<0:continue
                            x,y=pairs[index]
                            result,method=requested_exact(x,y)
                            permutations.append({'arm':arm,'rep':rep,'tap':tap,'pair':pair,'window':index,
                                'p_exact_requested':float(result.pvalue),**method,
                                'permutations':[permutation_p(x,y,block,20261027+serial*3+j)
                                    for j,block in enumerate([1,25,100])]})
                            serial+=1
            print(arm,rep,'primary_pmin',primary['ks_p_min'],flush=True)
    for name,rows in [('ks_tests',tests),('ks_groups',groups)]:
        with (OUT/(name+'.csv')).open('w',newline='') as fh:
            writer=csv.DictWriter(fh,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    for name,value in [('comparison',{'rows':rounds}),('dependence',{'rows':dependence}),
                       ('permutation',{'rows':permutations,'note':'D unchanged. Block exchangeability/stationarity not guaranteed; sensitivity only, primary unchanged.'}),
                       ('input_manifest',hashes)]:
        (OUT/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
    source=OUT/'source';source.mkdir(exist_ok=True)
    for p in [Path(__file__),Path('scripts/audits/audit_ks_sampling_20261027.py'),Path('scripts/audits/audit_ks_null_20261027.py')]:shutil.copyfile(p,source/p.name)
    (OUT/'analysis_source_manifest.json').write_text(json.dumps({
        'sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),Path('scripts/audits/summarize_packet_pacing_20261027.py')]},
        'revision_reason':'Added per-window exact fallback accounting after observed SciPy warning; unchanged samples, D, test definitions, seeds and thresholds. Preregistered source preserved separately.'},indent=2)+'\n')
    print('fresh KS tests',len(tests),'groups',len(groups),'permutation_windows',len(permutations),flush=True)


if __name__=='__main__':main()
