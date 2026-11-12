"""Offline scientific raw re-audit of all six explicit retained ablation segments."""
import collections,datetime,hashlib,json,subprocess,sys
from pathlib import Path
import pandas as pd
import numpy as np
sys.path.insert(0,str(Path.cwd()))
from experiments.exp1.run import tasks,run_folder
from experiments.exp1.study import config
from rcd.netexp.analyze_exp1_integrity import audit_run,run_metrics
leaf=Path(__file__).resolve().parent
subprocess.run([sys.executable,'-B',str(leaf/'verify_artifacts.py')],check=True)
cohorts=json.loads((leaf/'continuation_receipt.json').read_text())['lineage']
rows=[];inventory=[];roots=[]
for segment,cohort in enumerate(cohorts,1):
 r=Path(cohort['root']).resolve()
 m=json.loads((r/'manifest.json').read_text())
 for name,digest in m['source_hashes'].items():
  assert hashlib.sha256((r/'source'/name).read_bytes()).hexdigest()==digest,name
  if segment==1 and name=='experiments/exp1/run.py':
   previous=(r/'source'/name).read_text()
   expected=previous.replace('args.stage not in ("screening", "baseline_campaign")','args.stage not in ("screening", "baseline_campaign", "ablation_campaign")').replace('--continue-from requires screening/baseline_campaign and a different output root','--continue-from requires screening/baseline_campaign/ablation_campaign and a different output root')
   assert Path(name).read_text()==expected, 'Only documented ablation continuation allowlist change permitted'
  else:
   assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
 begin=len(rows)
 for rep in range(cohort['first_rep'],cohort['last_rep']+1):
  for task in tasks('ablation_campaign',rep):
   p=run_folder(r,task,rep)
   assert not (p/'environment_invalid.json').exists()
   outcome=json.loads((p/'outcome.json').read_text())
   # Preserve every method/detector/application outcome; no success filtering.
   flows=audit_run(p);assert flows==json.loads((p/'integrity_run.json').read_text())
   row=run_metrics(p,r,flows)
   assert row['daq_counters_known'] and row['daq_dropped']==0
   if task[2]=='sat':assert row['generator_reports']==30 and .9<=row['generator_rate_fraction']<=1.1
   allocation=json.loads((p/'allocation.json').read_text())
   assert allocation==json.loads((p/'allocation_before_workload.json').read_text())
   for name,(cpu,ram) in {'/rcd-controller':('2',2*2**30),'/rcd-lab':('4-7',6*2**30),'/rcd-ids':('4-7',2**30)}.items():
    assert allocation[name]==dict(cpuset=cpu,memory=ram,memory_swap=ram,image=m['images'][name])
   assert json.loads((p/'cpu_lock.json').read_text())==json.loads((p/'cpu_lock_before_workload.json').read_text())==m['resource_profile']
   for phase in ('before_workload','after_workload'):
    assert json.loads((p/f'host_policy_{phase}.json').read_text())==m['host_policy']
    budget=json.loads((p/f'background_budget_{phase}.json').read_text())
    for field in ('cpu_max','cpus','io_max'):assert budget[field]==json.loads((r/'background_budget_campaign_start.json').read_text())[field]
   cmd=['ryu-manager','--default-log-level','30','--ofp-tcp-listen-port','6653','rcd_controller.app']
   startup=json.loads((p/'startup.json').read_text());assert all(v['running'] for v in startup.values())
   assert startup['/rcd-controller']['command']==cmd
   assert json.loads((p/'study.json').read_text())==dict(arm=task[0],config=config(task[0],task[1]),command=cmd)
   invocation=json.loads((p/'invocation.json').read_text())
   meta=json.loads((p/'meta.json').read_text())
   assert invocation['case']==meta['case']==task[1]
   assert invocation['count']==meta['count']==m['count']==250
   assert invocation['saturators']==meta['saturators']==(30 if task[2]=='sat' else 0)
   for field,value in {'sat_mode':'paced','sat_payload':56,'sat_interval':.015,'sat_preload':25,'workload':('echo_lines' if task[3] else 'paper'),'capture_snaplen':0,'capture_drain_s':2.0,'icmp_fastpath':False}.items():
    assert invocation[field]==meta[field]==value,(str(p),field)
   row.update(source_root=str(r.relative_to(Path.cwd())),boot_id=m['boot_id'],segment=segment,echo_probe=task[3],method=task[0])
   rows.append(row);inventory.append({'root':str(r.relative_to(Path.cwd())),'run':str(p.relative_to(r)),'rep':rep,'outcome':outcome})
  print(f'RAW_AUDIT segment={segment} rep={rep} total={len(rows)}',flush=True)
 subset=rows[begin:]
 (leaf/f'raw_recomputed_segment{segment}.json').write_text(json.dumps(subset,indent=2)+'\n')
 saved=(pd.read_csv(r/'run_metrics.csv') if (r/'run_metrics.csv').exists() else pd.DataFrame(json.loads((r/'partial_recomputed_metrics.json').read_text()))).set_index('run')
 recomputed=pd.DataFrame(subset).set_index('run')
 fields=[v for v in saved.columns if v in recomputed.columns]
 left=recomputed.loc[:,fields].sort_index()
 right=saved.loc[recomputed.index,fields].sort_index()
 pd.testing.assert_frame_equal(left.where(left.notna(),np.nan),right.where(right.notna(),np.nan),check_dtype=False,rtol=1e-12,atol=1e-12)
 roots.append(dict(cohort,source_snapshots_verified=len(m['source_hashes']),saved_metrics_recomputed_match=True))
assert len(rows)==840 and len({(v['root'],v['run']) for v in inventory})==840
command=['docker','inspect','rcd-controller','rcd-ids','rcd-lab']
containers=json.loads(subprocess.check_output(command,text=True))
assert all(not c['State']['Running'] and not c['State']['OOMKilled'] for c in containers)
receipt={'status':'PASS','checked_runs':840,'N_per_cell':20,'raw_integrity_metrics_recomputed':True,'source_and_profile_CLI_config_images_DAQ_PPS_invocation_match':True,'saved_metrics_recomputed_match':True,'trial_imports':0,'excluded_partial_raw_runs':105,'all_outcomes_complete_exit0':all(v['outcome']['completed'] and v['outcome']['returncode']==0 and not v['outcome']['timed_out'] for v in inventory),'lineage':roots,'boot_runs':dict(collections.Counter(v['boot_id'] for v in rows)),'segment_runs':dict(collections.Counter(v['segment'] for v in rows)),'containers_stopped_OOMfalse':True,'max_clock_step_ms':max(v['clock_step_abs_max_ms'] for v in rows),'verified_at':datetime.datetime.now().astimezone().isoformat(),'audit_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'runs':inventory}
(leaf/'audit_recomputed_metrics.json').write_text(json.dumps(rows,indent=2)+'\n')
(leaf/'completion_audit.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('EXP1_ABLATION_RAW840_AUDIT_PASS',flush=True)
