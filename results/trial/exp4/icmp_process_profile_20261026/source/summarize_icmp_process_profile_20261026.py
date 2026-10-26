"""Summarize all process-profile runs, retaining failures and measured scope boundaries."""
import json
import re
from pathlib import Path
import pandas as pd
ROOT = Path('results/trial/exp4/icmp_process_profile_20261026')
rows=[]
for mode in ['control','cache_ping','cache_hping']:
    rounds=pd.read_csv(ROOT/mode/'rounds.csv').set_index('rep')
    for folder in sorted((ROOT/mode).glob('one_sat_r*')):
        rep=int(folder.name.rsplit('r',1)[1]); row={'mode':mode,'rep':rep, **rounds.loc[rep].to_dict()}
        processes=pd.read_csv(folder/'process_samples.csv'); costs={}
        for role,data in processes.groupby('role'):
            duration=data.t.max()-data.t.min(); names={}
            for (_,_,name), samples in data.groupby(['pid','start_ticks','name']):
                samples=samples.sort_values('t'); first,last=samples.iloc[0],samples.iloc[-1]
                entry=names.setdefault(name,{'user_s':0.,'system_s':0.,'processes':0})
                entry['user_s']+=float(last.user_s-first.user_s)
                entry['system_s']+=float(last.system_s-first.system_s); entry['processes']+=1
            for entry in names.values():
                entry['cpu_one_core_pct']=100*(entry['user_s']+entry['system_s'])/duration
            costs[role]={'duration_s':duration,'processes':names}
        row['process_costs']=costs
        scopes=pd.read_csv(folder/'scope_samples.csv');row['cgroups']={}
        for role,data in scopes.groupby('role'):
            data=data.sort_values('t'); first,last=data.iloc[0],data.iloc[-1]
            row['cgroups'][role]={'cpu_one_core_pct':float((last.usage_usec-first.usage_usec)/(last.t-first.t)/10000),
                                 'memory_peak_mib':float(data.memory_current.max()/2**20)}
        row['generator_logs']=[{'file':p.name,'tail':p.read_text().splitlines()[-5:]} for p in sorted(folder.glob('sat*_ping.txt'))]
        rows.append(row)
(ROOT/'profile_summary.json').write_text(json.dumps({'note':'PID CPU deltas are lower bounds for short-lived processes; residual cgroup CPU is not automatically OVS or softirq. Full-run means include setup. Configured rate is not achieved rate. All runs retained.','runs':rows},indent=2))
for row in rows:
    print(row['mode'],row['rep'],'RTT',row.get('rtt_mean'),'lab CPU',row['cgroups']['lab']['cpu_one_core_pct'],
          sorted([(n,round(v['cpu_one_core_pct'],2)) for n,v in row['process_costs']['lab']['processes'].items()],key=lambda x:-x[1])[:6])
