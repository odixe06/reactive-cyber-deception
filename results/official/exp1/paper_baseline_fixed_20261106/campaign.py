"""Launch the authorized fresh baseline after verified shared runtime validation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
VALIDATION=ROOT/'results/trial/exp1/cap4000_guard98_validation_20261106'
sys.path.insert(0,str(ROOT))
from experiments.exp1.run import run_folder


def main():
    assert not (OUT/'manifest.json').exists(),'Fresh cohort required; preserve any previous attempt'
    audit=json.loads((VALIDATION/'audit.json').read_text())
    validated=json.loads((VALIDATION/'manifest.json').read_text())
    assert audit['candidate_runtime_validated'] and audit['complete_runs']==14 and audit['operational_exclusions']==0
    assert all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
               for name,digest in validated['source_hashes'].items())
    command=[sys.executable,'-B','-u','-m','experiments.exp1.run','--stage','baseline_campaign','--out',str(OUT)]
    (OUT/'launch_receipt.json').write_text(json.dumps({'command':command,
        'validation':str(VALIDATION.relative_to(ROOT)),'validation_audit_sha256':hashlib.sha256((VALIDATION/'audit.json').read_bytes()).hexdigest(),
        'wrapper_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'official_imported_samples':0,'planned_blocks':20,'planned_runs':280},indent=2)+'\n')
    code=None
    try:
        code=subprocess.run(command,cwd=ROOT).returncode
    finally:
        subprocess.run(['docker','stop','rcd-controller','rcd-ids','rcd-lab'],capture_output=True,check=False)
        if (OUT/'manifest.json').exists():
            manifest=json.loads((OUT/'manifest.json').read_text())
            finalized,completed,metadata,reps=[],0,0,{}
            for task in manifest['plan']:
                run=run_folder(OUT,(task['arm'],task['case'],task['env'],task['echo_probe']),task['rep'])
                usable=not (run/'environment_invalid.json').exists()
                metadata+=int(usable and (run/'meta.json').exists())
                done=usable and all((run/name).exists() for name in ('meta.json','integrity_run.json','allocation.json','study.json'))
                finalized.append(done);reps.setdefault(task['rep'],[]).append(done)
                if (run/'outcome.json').exists():
                    completed+=int(usable and json.loads((run/'outcome.json').read_text())['completed'])
            excluded=ROOT/'results/trial/exp1/runtime_exclusions'/OUT.name
            paused=(OUT/'pause_checkpoint.json').exists()
            receipt={'status':'paused_environment' if paused else 'finished' if code==0 else 'failed',
                     'returncode':code,'planned_runs':len(manifest['plan']),'metadata_runs':metadata,
                     'finalized_observations':sum(finalized),'completed_runs':completed,
                     'pending_metadata_audit':metadata-sum(finalized),
                     'complete_blocks':sum(all(values) for values in reps.values()),
                     'excluded_blocks':len(list(excluded.glob('block*'))),'official_imported_samples':0}
            (OUT/'campaign_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    if code:
        raise SystemExit(code)
    receipt=json.loads((OUT/'campaign_receipt.json').read_text())
    assert receipt['status']=='paused_environment' or receipt['finalized_observations']==280
    print('EXP1_FIXED_BASELINE_WORKFLOW_COMPLETE',flush=True)


if __name__=='__main__':
    main()
