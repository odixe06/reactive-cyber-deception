"""Offline report of audited full data and independent frozen baseline campaign."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t
sys.path.insert(0,str(Path.cwd()))
from experiments.exp1.report_screening import wilson
from experiments.exp1.run import run_folder,tasks
root=Path(__file__).resolve().parent
baseline=Path('results/official/exp1/paper_baseline_kernel43_3600_resume_20261110')
m=json.loads((root/'manifest.json').read_text())
receipt=json.loads((root/'campaign_receipt.json').read_text())
assert receipt['status']=='PASS' and receipt['checked_runs']==280
full=pd.DataFrame(json.loads((root/'audit_recomputed_metrics.json').read_text())).sort_values('run').reset_index(drop=True)
saved=pd.read_csv(root/'run_metrics.csv').sort_values('run').reset_index(drop=True)
pd.testing.assert_frame_equal(full.where(full.notna(),float('nan')),saved,check_dtype=False,rtol=1e-12,atol=1e-12)
controls=json.loads((root/'control_map.json').read_text())
lookup=full.set_index('run')
full['p99_minus_control_ms']=full['run'].map(lambda r:float(lookup.loc[r,'rtt_p99_worst_client'])-float(lookup.loc[controls[r],'rtt_p99_worst_client']) if r in controls else np.nan)
full['echo_probe']=full['run'].str.contains('/probes/echo_lines/')
full['source_root']=str(root.relative_to(Path.cwd()))
full['boot_id']=m['boot_id']
outcomes=[]
for rep in range(1,21):
 for task in tasks('full_campaign',rep):
  run=run_folder(root,task,rep)
  outcome=json.loads((run/'outcome.json').read_text())
  assert outcome['completed'] and not outcome['timed_out'] and outcome['returncode']==0
  logs=(run/'controller_stdout.txt').read_text()
  assert 'Traceback (most recent call last)' not in logs and 'Error handling' not in logs
  assert len(list(run.glob('a*.pcap')))==(2 if task[1]=='two' else 1)
  outcomes.append({'run':str(run.relative_to(root)),'rep':rep,'outcome':outcome})
assert len(outcomes)==280
for key,g in full.groupby(['arm','case','env']): assert len(g)==20,key
assert not full.capture_missing_ids.any() and not full.ids_missing_sent_ids.any()
full.to_csv(root/'campaign_run_metrics.csv',index=False)
b=pd.read_csv(baseline/'campaign_run_metrics.csv')
assert len(b)==280 and json.loads((baseline/'campaign_receipt.json').read_text())['status']=='PASS'
data=pd.concat([b.assign(campaign='baseline'),full.assign(campaign='full')],ignore_index=True)
identity={'campaign','arm','case','env','rep','run','source_root','boot_id','echo_probe','run_completed','run_timed_out','run_returncode'}
metrics=[c for c in full if c not in identity and c in b]
aggregates=[];rates=[]
for scope,groups in [('combined',['campaign','arm','case','env','echo_probe']),('by_boot',['campaign','arm','case','env','echo_probe','boot_id'])]:
 for key,g in data.groupby(groups,sort=True):
  row=dict(zip(groups,key),scope=scope,N_runs=len(g))
  for field in metrics:
   vals=pd.to_numeric(g[field],errors='coerce').dropna()
   row.update({field+'_mean':vals.mean(),field+'_sd':vals.std(ddof=1),field+'_n_valid':len(vals)})
  aggregates.append(row)
  for field in ('handover_route_success_all','alert_schedule_success_all','header_changed_any','verified_echo_success_all'):
   vals=g[field].dropna().astype(bool);yes=int(vals.sum());lo,hi=wilson(yes,len(vals))
   rates.append(dict(zip(groups,key),scope=scope,metric=field,yes=yes,known=len(vals),unknown=len(g)-len(vals),wilson95_low=lo,wilson95_high=hi))
pd.DataFrame(aggregates).to_csv(root/'baseline_full_aggregate.csv',index=False)
pd.DataFrame(rates).to_csv(root/'baseline_full_rates.csv',index=False)
contrasts=[]
for (case,env,echo),g in data[~data.arm.str.startswith('controls/')].groupby(['case','env','echo_probe']):
 for field in metrics:
  a=pd.to_numeric(g[g.campaign=='full'][field],errors='coerce').dropna()
  z=pd.to_numeric(g[g.campaign=='baseline'][field],errors='coerce').dropna()
  row=dict(case=case,env=env,echo_probe=echo,metric=field,n_full=len(a),n_baseline=len(z),mean_full=a.mean(),mean_baseline=z.mean(),difference_full_minus_baseline=a.mean()-z.mean(),ci95_low=None,ci95_high=None,degenerate=False)
  # Boolean rates have Wilson intervals, not a Student-t difference interval.
  if field not in ('handover_route_success_all','alert_schedule_success_all','header_changed_any','verified_echo_success_all','daq_counters_known') and len(a)>1 and len(z)>1:
   va,vz=a.var(ddof=1)/len(a),z.var(ddof=1)/len(z);se=np.sqrt(va+vz)
   if se:
    df=(va+vz)**2/(va**2/(len(a)-1)+vz**2/(len(z)-1));margin=t.ppf(.975,df)*se
    row.update(ci95_low=row['difference_full_minus_baseline']-margin,ci95_high=row['difference_full_minus_baseline']+margin)
   else:row.update(ci95_low=row['difference_full_minus_baseline'],ci95_high=row['difference_full_minus_baseline'],degenerate=True)
  contrasts.append(row)
pd.DataFrame(contrasts).to_csv(root/'baseline_full_contrasts.csv',index=False)
checks={'status':'PASS','official_runs':280,'validation_imported':0,'source_snapshots':len(m['source_hashes']),'raw_reaudit_receipt':'campaign_receipt.json','metric_CSV_recomputed_match':True,'outcomes_complete_exit0':True,'controller_exceptions':0,'protected_capture_IDS_missing_ids':0,'max_clock_step_ms':float(full.clock_step_abs_max_ms.max()),'baseline_metrics_sha256':hashlib.sha256((baseline/'campaign_run_metrics.csv').read_bytes()).hexdigest(),'full_manifest_sha256':hashlib.sha256((root/'manifest.json').read_bytes()).hexdigest(),'source_hashes':m['source_hashes'],'runs':outcomes}
(root/'completion_audit.json').write_text(json.dumps(checks,indent=2)+'\n')
# Export scientific figure: mean +/- sample SD across runs, not packet replicates.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
labels=[(c,e) for c in ('one','seq','two') for e in ('nosat','sat')]
fig,axes=plt.subplots(1,3,figsize=(15,4.6))
for ax,field,title in zip(axes,('rtt_p99_worst_client','p99_minus_control_ms','ctrl_cpu_mean'),('RTT p99 (ms)','RTT p99 minus own matched control (ms)','Controller CPU (% of one logical CPU)')):
 for i,(campaign,color) in enumerate([('baseline','#c55c33'),('full','#19728c')]):
  groups=[data[(data.campaign==campaign)&~data.arm.str.startswith('controls/')&~data.echo_probe&(data['case']==c)&(data.env==e)][field] for c,e in labels]
  ax.bar(np.arange(6)+(i-.5)*.38,[g.mean() for g in groups],.38,yerr=[g.std(ddof=1) for g in groups],capsize=2,label=campaign,color=color)
 ax.set_xticks(np.arange(6),[c+'\n'+e for c,e in labels]);ax.set_title(title,fontsize=10);ax.axhline(0,color='black',lw=.5);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
axes[0].legend();fig.suptitle('Exp1 plaintext: independent campaigns, N=20/cell; mean +/- sample SD')
fig.tight_layout();fig.savefig(root/'baseline_full.png',dpi=180);fig.savefig(root/'baseline_full.pdf');plt.close(fig)
print('REPORT_DATA_READY',len(full))
print(pd.DataFrame(contrasts).query("metric in ['rtt_p99_worst_client','p99_minus_control_ms','ctrl_cpu_mean'] and not echo_probe")[['case','env','metric','difference_full_minus_baseline','ci95_low','ci95_high']].round(4).to_string(index=False))
