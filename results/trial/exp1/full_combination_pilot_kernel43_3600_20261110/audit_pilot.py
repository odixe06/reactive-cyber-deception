import hashlib,json,sys
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path.cwd()))
from experiments.exp1.run import tasks,run_folder
from experiments.exp1.study import config
from rcd.netexp.analyze_exp1_integrity import audit_run,run_metrics
root=Path(__file__).resolve().parent
m=json.loads((root/'manifest.json').read_text())
assert not (root/'pause_checkpoint.json').exists()
assert not any((Path('results/trial/exp1/runtime_exclusions')/root.name).glob('*/exclusion.json'))
for name,digest in m['source_hashes'].items():
 assert hashlib.sha256((root/'source'/name).read_bytes()).hexdigest()==digest,name
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
rows=[]
for task in tasks('pilot',1):
 run=run_folder(root,task,1)
 outcome=json.loads((run/'outcome.json').read_text())
 assert outcome['completed'] and outcome['returncode']==0 and not outcome['timed_out']
 assert not (run/'environment_invalid.json').exists()
 flows=audit_run(run)
 assert flows==json.loads((run/'integrity_run.json').read_text())
 row=run_metrics(run,root,flows)
 allocation=json.loads((run/'allocation.json').read_text())
 assert allocation==json.loads((run/'allocation_before_workload.json').read_text())
 for name,(cpu,ram) in {'/rcd-controller':('2',2*2**30),'/rcd-lab':('4-7',6*2**30),'/rcd-ids':('4-7',2**30)}.items():
  assert allocation[name]=={'cpuset':cpu,'memory':ram,'memory_swap':ram,'image':m['images'][name]}
 assert json.loads((run/'cpu_lock.json').read_text())==json.loads((run/'cpu_lock_before_workload.json').read_text())==m['resource_profile']
 for phase in ('before_workload','after_workload'):
  assert json.loads((run/f'host_policy_{phase}.json').read_text())==m['host_policy']
  b=json.loads((run/f'background_budget_{phase}.json').read_text())
  assert b['cpu_max']=='200000 100000' and b['cpus']=='8-15' and b['io_max']=='259:0 rbps=16777216 wbps=16777216 riops=max wiops=max'
 startup=json.loads((run/'startup.json').read_text())
 wanted=['ryu-manager','--default-log-level','30','--ofp-tcp-listen-port','6653','rcd_controller.author_baseline' if task[0].startswith('baseline') else 'rcd_controller.app']
 assert all(s['running'] for s in startup.values()) and startup['/rcd-controller']['command']==wanted
 study=json.loads((run/'study.json').read_text())
 assert study=={'arm':task[0],'config':config(task[0],task[1]),'command':wanted}
 assert row['daq_counters_known'] and row['daq_dropped']==0
 assert row['capture_missing_ids']==row['ids_missing_sent_ids']==0
 if task[2]=='sat':assert row['generator_reports']==30 and .9<=row['generator_rate_fraction']<=1.1
 rows.append(row)
assert len(rows)==23
actual=pd.DataFrame(rows).sort_values('run').reset_index(drop=True)
saved=pd.read_csv(root/'run_metrics.csv').sort_values('run').reset_index(drop=True)
pd.testing.assert_frame_equal(actual.where(actual.notna(), float("nan")),saved,check_dtype=False,rtol=1e-12,atol=1e-12)
actual.to_csv(root/'audit_recomputed_metrics.csv',index=False)
receipt={'status':'PASS','runs':23,'raw_flows_and_metrics_recomputed':True,'source_snapshots_verified':len(m['source_hashes']),'operational_exclusions':0,'CLI_config_images_resources_policy_IRQ_budget_match':True,'DAQ_known_zero_drop':True,'protected_capture_IDS_complete':True,'ICMP_PPS_pass':True,'max_clock_step_ms':float(actual.clock_step_abs_max_ms.max()),'official_imported_runs':0,'limitations':'N1 smoke; one/nosat controls are not matched seq/nosat controls; no efficacy decision from this pilot.'}
(root/'audit.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
print(actual[['arm','case','env','backend_missing_total','backend_duplicate_executions','reply_id_mismatches','header_changed_any','handover_route_success_all','alert_schedule_success_all','ctrl_cpu_mean','rtt_p99_worst_client']].to_string(index=False))
