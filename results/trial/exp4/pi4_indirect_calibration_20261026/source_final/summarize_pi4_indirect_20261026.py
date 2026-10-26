"""All Exp4 surrogate runs: functions, raw CPU scopes and limited paper latency comparison."""
import json
import math
import re
from pathlib import Path
import pandas as pd
ROOT=Path('results/trial/exp4')
calibration=json.loads((ROOT/'pi4_indirect_calibration_20261026/calibration.json').read_text())
rows=[]
for label in ['1500','1800']:
    folder=ROOT/f'pi4_{label}_indirect_20261026'
    rounds=pd.read_csv(folder/'rounds.csv')
    for _,record in rounds.iterrows():
        row={'reference_mhz':label,'reference_valid':False,'actual_host_cpu_quota':calibration['profiles'][label]['quota_us']/10000,**record.to_dict()}
        run=folder/f'one_{record["env"]}_r{int(record["rep"])}'
        scopes=pd.read_csv(run/'scope_samples.csv');row['cgroup_scopes']={}
        for role,data in scopes.groupby('role'):
            data=data.sort_values('t');first,last=data.iloc[0],data.iloc[-1]
            row['cgroup_scopes'][role]={'cpu_one_host_core_pct':float((last.usage_usec-first.usage_usec)/(last.t-first.t)/10000),
                                     'memory_peak_mib':float(data.memory_current.max()/2**20)}
        finished=json.loads((run/'meta.json').read_text())['finished']
        row['scope_profiling_covers_workload_end']=all(data.t.max()>=finished for _,data in scopes.groupby('role'))
        row['scope_sampling_max_gap_s']=float(max(data.sort_values('t').t.diff().max() for _,data in scopes.groupby('role')))
        row['scope_samples_regular']=row['scope_sampling_max_gap_s']<=2
        row['controller_pct_of_assigned_quota']=row['cgroup_scopes']['controller']['cpu_one_host_core_pct']/(calibration['profiles'][label]['quota_us']/10000)
        if not row['scope_profiling_covers_workload_end'] or not row['scope_samples_regular']:row['controller_pct_of_assigned_quota']=None
        pings=[]
        for source in sorted(run.glob('sat*_ping.txt')):
            m=re.search(r'(\d+) packets transmitted, (\d+) received,.*time (\d+)ms',source.read_text())
            if m:
                sent,received,ms=map(int,m.groups());pings.append({'sent':sent,'received':received,'duration_ms':ms,'sent_per_s':sent/(ms/1000) if ms else None})
        row['closed_loop_sources']=pings
        row['echo_sent_per_s_sum']=sum(p['sent_per_s'] for p in pings if p['sent_per_s'] is not None)
        rtts=pd.read_csv(run/'rtt_a1.csv')
        values=pd.to_numeric(rtts['rtt_ms'],errors='coerce').dropna() if len(rtts) else pd.Series(dtype=float)
        row['reply_rtt_over_500ms_fraction']=float((values>500).mean()) if len(values) else None
        row['normal_distance_to_paper_150ms']=abs(float(record['rtt_mean'])-150) if record['env']=='nosat' else None
        rows.append(row)

def finite(value):
    if isinstance(value,dict):return {k:finite(v) for k,v in value.items()}
    if isinstance(value,list):return [finite(v) for v in value]
    if isinstance(value,float) and not math.isfinite(value):return None
    return value
output={'reference_validation':json.loads((ROOT/'pi4_indirect_calibration_20261026/reference_validation.json').read_text()),'note':'Reference pair REJECTED after hidden worker-count mismatch. Four measured runs are only0.46/0.50host-core budget observations; planned12stopped. Last1800sat scope sampler has43s gap during intentional method-stop; resource profile marked incomplete/irregular, raw controller/RTT metrics remain. Labels1500/1800 identify public CPU benchmark references, not emulated ARM clocks. Normal150ms is also configured netem baseline; proximity alone cannot validate CPU calibration. Saturated500ms is a qualitative paper reference, not a mean target/acceptance gate. CPU/RAM scope differs; no overall hardware-fidelity ranking. All failures retained.','runs':rows}
(ROOT/'pi4_indirect_calibration_20261026/network_comparison.json').write_text(json.dumps(finite(output),indent=2,allow_nan=False))
for row in rows:
    print(row['reference_mhz'],row['env'],row['rep'],'RTT',row['rtt_mean'],'lost',row['lost'],'cut',row['cut_pkt'],'quotaCPU',row['controller_pct_of_assigned_quota'],'RSS',row['ctrl_rss_max'])
