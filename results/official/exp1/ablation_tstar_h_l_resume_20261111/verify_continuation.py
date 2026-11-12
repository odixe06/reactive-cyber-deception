"""Completion receipt for new672; combined scientific raw audit follows notification."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from experiments.exp1.run import tasks,run_folder
root=Path(__file__).resolve().parent
parent=Path('results/official/exp1/ablation_tstar_h_l_kernel43_3600_20261110').resolve()
m=json.loads((root/'manifest.json').read_text())
assert m['stage']=='ablation_campaign' and m['first_rep']==5 and m['last_rep']==20 and len(m['plan'])==672
assert not (root/'pause_checkpoint.json').exists(),'Operational stop; no retry'
assert not any((Path('results/trial/exp1/runtime_exclusions')/root.name).glob('*/exclusion.json'))
assert m['continuation']['inherited_complete_reps']==[1,2,3,4]
assert m['continuation']['parent']==str(parent.relative_to(Path.cwd()))
assert hashlib.sha256((parent/'manifest.json').read_bytes()).hexdigest()==m['continuation']['parent_manifest_sha256']
old=json.loads((parent/'manifest.json').read_text())
assert set(old['source_hashes'])==set(m['source_hashes'])
assert {n for n,h in old['source_hashes'].items() if h!=m['source_hashes'][n]}=={'experiments/exp1/run.py'}
for source,manifest in ((parent,old),(root,m)):
 for name,digest in manifest['source_hashes'].items():
  assert hashlib.sha256((source/'source'/name).read_bytes()).hexdigest()==digest,name
  if source==root:assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
required=('outcome.json','meta.json','integrity_run.json','study.json','cpu_lock_before_workload.json','cpu_lock.json','allocation.json','startup.json','background_budget_before_workload.json','background_budget_after_workload.json')
rows=[]
for rep in range(1,21):
 source=parent if rep<=4 else root
 for task in tasks('ablation_campaign',rep):
  run=run_folder(source,task,rep)
  assert not (run/'environment_invalid.json').exists(),str(run)
  assert all((run/f).is_file() for f in required),str(run)
  rows.append({'root':str(source),'run':str(run.relative_to(source)),'rep':rep,'outcome':json.loads((run/'outcome.json').read_text())})
assert len(rows)==840
assert len(list(parent.rglob('meta.json')))==168 and len(list(root.rglob('meta.json')))==672
mapping=json.loads((root/'control_map.json').read_text())
assert len(mapping)==448 and all((root/control/'meta.json').is_file() for control in mapping.values())
receipt={'status':'ARTIFACTS_COMPLETE_RAW_REAUDIT_PENDING','new_runs':672,'retained_parent_runs':168,'total_runs':840,'partial_trial_imports':0,'source_snapshots_verified':{'parent':len(old['source_hashes']),'continuation':len(m['source_hashes'])},'boot_strata_N_per_cell':[4,16],'raw_audit_pending':True,'runs':rows}
(root/'continuation_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('EXP1_ABLATION_RESUME672_ARTIFACTS_COMPLETE',flush=True)
