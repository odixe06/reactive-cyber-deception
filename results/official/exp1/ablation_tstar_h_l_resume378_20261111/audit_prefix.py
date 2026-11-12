"""Audit only complete new blocks12-14; no declaration of full840 completion."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from experiments.exp1.run import tasks,run_folder
from experiments.exp1.study import config
from rcd.netexp.analyze_exp1_integrity import audit_run,run_metrics
r=Path(__file__).resolve().parent
m=json.loads((r/'manifest.json').read_text())
for name,digest in m['source_hashes'].items():
 assert hashlib.sha256((r/'source'/name).read_bytes()).hexdigest()==digest,name
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
rows=[];inventory=[]
for rep in range(12,15):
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
  rows.append(row);inventory.append({'run':str(p.relative_to(r)),'rep':rep,'outcome':outcome})
assert len(rows)==126
receipt={'status':'PASS_COMPLETE_PREFIX_ONLY','checked_runs':126,'complete_repetitions':[12,13,14],'source_snapshots_verified':len(m['source_hashes']),'raw_integrity_metrics_recomputed':True,'profile_CLI_config_images_DAQ_PPS_match':True,'all_prefix_outcomes_complete_exit0':all(v['outcome']['completed'] and v['outcome']['returncode']==0 and not v['outcome']['timed_out'] for v in inventory),'retained_ancestor_runs':462,'combined_prefix_runs':588,'combined_N_per_cell':14,'boot_strata_N':[4,7,3],'segment_strata_N':[4,5,2,3],'target_runs':840,'campaign_complete':False,'next_rep':15,'remaining_runs':252,'runs':inventory}
(r/'partial_recomputed_metrics.json').write_text(json.dumps(rows,indent=2)+'\n')
(r/'partial_audit.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PREFIX_RAW_AUDIT_PASS new126+old462=588 nextrep15 remaining252',flush=True)
