"""Report every matched run/window and buffered publisher timings; no promotion."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from rcd.netexp.analyze_exp1_tls import analyse,compare,read_flow,redirection,window
from scripts.run_pipeline_trials_20261027 import ARMS,ROOT
from scripts.summarize_packet_pacing_20261027 import capture_diagnostics,diagnostics,ks


def quantiles(a):
    return dict(zip(['p01','p50','p95','p99','max'],map(float,np.quantile(a,[.01,.5,.95,.99,1])))) if len(a) else None


def timing(run):
    with (run/'publish_timing.csv').open() as fh:events=list(csv.DictReader(fh))
    starts={int(r['index']):r for r in events if r['event']=='publish_start'}
    returns={int(r['index']):r for r in events if r['event']=='publish_return'}
    done={int(r['mid']):r for r in events if r['event']=='publish_done'}
    writes=[r for r in events if r['event']=='socket_write' and r['packet_type']=='3']
    socket_rows=[r for r in events if r['event']=='socket_write']
    ordered=sorted(starts)
    full=bool(len(writes)==len(starts) and all(int(r['size'])==int(r['sent'])==1026 for r in writes))
    completed=[i for i in ordered if i in returns and int(returns[i]['mid']) in done]
    assert len(completed)==len(starts)==8700,(run,'incomplete trace coverage')
    delays=[(int(done[int(returns[i]['mid'])]['t_ns'])-int(starts[i]['t_ns']))/1000 for i in completed]
    return {'messages':len(starts),'completion_coverage':len(completed)/len(starts),
        'publish_to_qos0_complete_us':quantiles(delays),
        'deadline_lateness_us':quantiles([(int(r['t_ns'])-int(r['deadline_ns']))/1000 for r in starts.values()]),
        'publish_call_us':quantiles([(int(returns[i]['t_ns'])-int(starts[i]['t_ns']))/1000 for i in ordered]),
        'one_write_per_publish':full,'publish_to_socket_write_us':quantiles([
            (int(w['start_ns'])-int(starts[i]['t_ns']))/1000 for i,w in zip(ordered,writes)]) if full else None,
        'socket_intervals':diagnostics(np.diff([int(r['start_ns']) for r in writes])/1e9) if full else None,
        'send_threads':sorted({r['thread'] for r in writes}),
        'publish_threads':sorted({r['thread'] for r in starts.values()}),
        'partial_writes':sum(int(r['sent'])<int(r['size']) for r in socket_rows),
        'completion_before_return':sum(int(done[int(returns[i]['mid'])]['t_ns'])<int(returns[i]['t_ns']) for i in completed),
        'note':'QoS0 completion/kernel socket acceptance, not broker ACK or wire departure. Whole58s trace; no wallclock anchor assumed.'}


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--experiment',choices=list(ARMS),required=True)
    args=ap.parse_args();proto='h2' if args.experiment=='h2' else 'mqtt'
    for name in ARMS[args.experiment]:
        root=ROOT/f'{name}_20261027';rows=[];tests=[]
        for run in sorted((root/'redirect').glob(f'{proto}_r*')):
            if not (run/'meta.json').exists():continue
            rep=int(run.name.split('_r')[1]);paths=[run,*[root/'control'/f'{proto}_r{n}' for n in (2*rep-1,2*rep)]]
            if not all((p/'meta.json').exists() for p in paths):continue
            r=redirection(run,proto);assert r is not None,run
            a,b,c=[window(p,proto,r,20) for p in paths]
            primary=analyse(run,paths[1]);repeat=compare(c,b)
            for kind,x,y in [('redirect_control',a['ipi'],b['ipi']),('repeat_control',c['ipi'],b['ipi'])]:
                for i in range(0,min(len(x),len(y))-499,500):
                    result=ks_2samp(x[i:i+500],y[i:i+500],alternative='two-sided',method='auto')
                    tests.append({'rep':rep,'kind':kind,'window':i//500,'n_a':500,'n_b':500,
                                  'D':float(result.statistic),'p':float(result.pvalue)})
            phases=['redirect','control','repeat'];entry={'rep':rep,'primary':primary,'primary_ks':ks(a['ipi'],b['ipi']),
                'repeat_control':repeat,'repeat_ks':ks(c['ipi'],b['ipi']),
                'host_cpu_mean':{phase:float(pd.read_csv(p/'host_samples.csv').host_cpu_pct.mean()) for phase,p in zip(phases,paths)}}
            entry['all_primary_gates']=bool(primary['session_continues'] and primary['redirected']
                and not primary['rst_seen_by_attacker'] and primary['ks_windows']>0 and primary['ks_p_min']>.1
                and primary['d_rtt_ms']<=3 and abs(primary['d_th_pct'])<=2 and primary['retrans_pct']<.2)
            if proto=='mqtt':entry['publisher_timing']={phase:timing(p) for phase,p in zip(phases,paths)}
            else:entry['capture']={phase:capture_diagnostics(p,r) for phase,p in zip(phases,paths)}
            rows.append(entry)
        result={'arm':name,'rows':rows,'primary_all_gate_passes':sum(r['all_primary_gates'] for r in rows),
            'network_replicates':len(rows),'note':'All windows retained; primary unchanged, separate fresh cohort, no automated promotion.'}
        (root/'comparison.json').write_text(json.dumps(result,indent=2,default=lambda v:v.item()))
        if tests:
            with (root/'window_tests.csv').open('w',newline='') as fh:
                w=csv.DictWriter(fh,fieldnames=list(tests[0]));w.writeheader();w.writerows(tests)
        hashes={}
        for p in sorted(root.rglob('*')):
            if not p.is_file() or 'source' in p.parts or p.name in {'README.md','comparison.json','window_tests.csv','raw_manifest.json','analysis_manifest.json'}:continue
            with p.open('rb') as fh:hashes[str(p.relative_to(root))]=hashlib.file_digest(fh,'sha256').hexdigest()
        (root/'raw_manifest.json').write_text(json.dumps(hashes,indent=2))
        script=Path(__file__);(root/'source'/script.name).write_bytes(script.read_bytes())
        (root/'analysis_manifest.json').write_text(json.dumps({'summary_source_sha256':hashlib.sha256(script.read_bytes()).hexdigest()},indent=2))
        print(name, 'replicates',len(rows),'all gates',result['primary_all_gate_passes'],flush=True)
        for r in rows:print(r['rep'],r['primary_ks'], 'repeat',r['repeat_ks'],flush=True)


if __name__=='__main__':main()
