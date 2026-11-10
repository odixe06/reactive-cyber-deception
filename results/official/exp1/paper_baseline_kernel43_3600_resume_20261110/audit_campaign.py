import collections,hashlib,json,sys
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path.cwd()))
from experiments.exp1.run import tasks,run_folder
from rcd.netexp.analyze_exp1_integrity import audit_run,run_metrics
from experiments.exp1.resources import verify_allocation
from experiments.exp1.host_policy import capture_policy,load_policy
from experiments.exp1.runtime_robustness import verify_partition_budget
parent=Path('results/official/exp1/paper_baseline_kernel43_3600_20261110')
root=Path('results/official/exp1/paper_baseline_kernel43_3600_resume_20261110')
manifests={p:json.loads((p/'manifest.json').read_text()) for p in (parent,root)}
old,new=manifests[parent],manifests[root]
assert new['continuation']['inherited_complete_reps']==list(range(1,19))
assert hashlib.sha256((parent/'manifest.json').read_bytes()).hexdigest()==new['continuation']['parent_manifest_sha256']
assert {n for n in old['source_hashes'] if old['source_hashes'][n]!=new['source_hashes'][n]}=={'experiments/exp1/run.py'}
for p,m in manifests.items():
    assert not (p/'pause_checkpoint.json').exists()
    assert not any((Path('results/trial/exp1/runtime_exclusions')/p.name).glob('*/exclusion.json'))
    for name,digest in m['source_hashes'].items():
        assert hashlib.sha256((p/'source'/name).read_bytes()).hexdigest()==digest,name
        if p==root:assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
rows=[];inventory=[]
for rep in range(1,21):
    p=parent if rep<=18 else root;m=manifests[p]
    for task in tasks('baseline_campaign',rep):
        run=run_folder(p,task,rep)
        assert not (run/'environment_invalid.json').exists()
        outcome=json.loads((run/'outcome.json').read_text())
        assert outcome['completed'] and outcome['returncode']==0 and not outcome['timed_out'],str(run)
        flows=audit_run(run);assert flows==json.loads((run/'integrity_run.json').read_text()),str(run)
        row=run_metrics(run,p,flows)
        allocation=json.loads((run/'allocation.json').read_text())
        assert allocation==json.loads((run/'allocation_before_workload.json').read_text())
        for name,(cpu,ram) in {'/rcd-controller':('2',2*2**30),'/rcd-lab':('4-7',6*2**30),'/rcd-ids':('4-7',2**30)}.items():
            assert allocation[name]=={'cpuset':cpu,'memory':ram,'memory_swap':ram,'image':m['images'][name]}
        assert json.loads((run/'cpu_lock.json').read_text())==json.loads((run/'cpu_lock_before_workload.json').read_text())==m['resource_profile']
        for phase in ('before_workload','after_workload'):
            assert json.loads((run/f'host_policy_{phase}.json').read_text())==m['host_policy']
            b=json.loads((run/f'background_budget_{phase}.json').read_text())
            assert b['cpu_max']=='200000 100000' and b['cpus']=='8-15' and b['io_max']=='259:0 rbps=16777216 wbps=16777216 riops=max wiops=max'
        startup=json.loads((run/'startup.json').read_text());assert all(s['running'] for s in startup.values())
        assert startup['/rcd-controller']['command']==['ryu-manager','--default-log-level','30','--ofp-tcp-listen-port','6653','rcd_controller.author_baseline']
        assert row['daq_counters_known'] and row['daq_dropped']==0
        if task[2]=='sat':assert row['generator_reports']==30 and .9<=row['generator_rate_fraction']<=1.1
        row.update(source_root=str(p),boot_id=m['boot_id'],echo_probe=task[3],run_completed=outcome['completed'],run_timed_out=outcome['timed_out'],run_returncode=outcome['returncode'])
        rows.append(row)
        inventory.append({'root':str(p),'run':str(run.relative_to(p)),'rep':rep,'outcome':outcome})
assert len(rows)==280
by_key={(r['rep'],r['case'],r['env'],r['echo_probe'],r['arm'].startswith('controls/')):r for r in rows}
assert len(by_key)==280
for r in rows:
    if not r['arm'].startswith('controls/'):
        control=by_key[(r['rep'],r['case'],r['env'],r['echo_probe'],True)]
        r['p99_minus_control_ms']=r['rtt_p99_worst_client']-control['rtt_p99_worst_client']
data=pd.DataFrame(rows);data.to_csv(root/'campaign_run_metrics.csv',index=False)
identity={'arm','case','env','rep','run','source_root','boot_id','echo_probe'}
fields=[k for k in data if k not in identity]
aggregates=[]
for extra in ([],['boot_id']):
    groups=['arm','case','env','echo_probe']+extra
    for key,group in data.groupby(groups,sort=True):
        assert len(group)==(20 if not extra else (18 if group['rep'].min()<=18 else 2))
        row=dict(zip(groups,key),N_runs=len(group),scope='combined' if not extra else 'by_boot')
        for field in fields:
            vals=pd.to_numeric(group[field],errors='coerce')
            row.update({field+'_mean':vals.mean(),field+'_sd':vals.std(ddof=1),field+'_n_valid':vals.count()})
        aggregates.append(row)
pd.DataFrame(aggregates).to_csv(root/'campaign_aggregate.csv',index=False)
records=verify_allocation(root,new['images']);assert all(not r['State']['Running'] for r in records)
assert capture_policy()==load_policy()==new['host_policy'];verify_partition_budget()
receipt={'status':'PASS','total_runs':280,'primary_runs':120,'matched_controls':120,'echo_runs_including_controls':40,'complete_blocks':20,'parent_retained_runs':252,'new_runs':28,'excluded_parent_partial_finalized':8,'excluded_parent_pending':1,'raw_flows_recomputed':280,'source_snapshots_verified':{'parent':len(old['source_hashes']),'continuation':len(new['source_hashes'])},'operational_exclusions':0,'all_outcomes_complete_exit0':True,'resources_images_policy_CLI_within_boot_IRQ_budget_match':True,'all_DAQ_known_zero_drop':True,'all_sat_PPS_pass':True,'containers_stopped':True,'irq_limitation':'Owner accepts cross-boot equal affinity distribution; legacy per-device identity unknown. Exact within-boot comparison retained.','analysis':'Combined means/SD plus separate boot strata; partial parent19 excluded; no trial imports.','runs':inventory}
(root/'campaign_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
primary=data[~data.arm.str.startswith('controls/')]
print('AUDIT280_PASS',len(rows),'rows;20/cell;252parent+28new')
print(primary.groupby(['arm','case','env'])[['rtt_mean_clients','rtt_p99_worst_client','ctrl_cpu_mean']].mean().round(3).to_string())
for label,d in [('PRIMARY',primary),('CONTROL',data[data.arm.str.startswith('controls/')])]:
    print(label,'route',int(d.handover_route_success_all.sum()),'/',len(d),'alerts',int(d.alert_schedule_success_all.sum()),'/',len(d),'backend_missing',int(d.backend_missing_total.sum()),'backend_duplicates',int(d.backend_duplicate_executions.sum()),'reply_id_mismatches',int(d.reply_id_mismatches.sum()),'echo_pass',int(d.verified_echo_success_all.fillna(False).sum()),'/',int(d.verified_echo_success_all.notna().sum()),'RST',int(d.rst_seen.sum()),'reply_coverage_min',d.reply_coverage_min.min())
