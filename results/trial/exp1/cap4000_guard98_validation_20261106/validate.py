"""Run the shared 14-case validation and always stop the stack afterward."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent


def main():
    command = [sys.executable,'-B','-u','-m','experiments.exp1.run',
               '--stage','baseline_runtime_validation','--out',str(OUT)]
    (OUT/'workflow.json').write_text(json.dumps({'command':command,
        'wrapper_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'official_imported_samples':0},indent=2)+'\n')
    try:
        subprocess.run(command,cwd=ROOT,check=True)
        manifest=json.loads((OUT/'manifest.json').read_text())
        assert len(manifest['plan'])==14
        excluded=ROOT/'results/trial/exp1/runtime_exclusions'/OUT.name
        receipt={'planned':14,'complete_metadata':len(list(OUT.rglob('meta.json'))),
                 'controlled_pause':(OUT/'pause_checkpoint.json').exists(),
                 'excluded_blocks':len(list(excluded.glob('block*'))),
                 'official_imported_samples':0,'audit_required':True}
        if not receipt['controlled_pause']:
            assert receipt['complete_metadata']==14
            assert (OUT/'run_metrics.csv').exists()
        (OUT/'workflow_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    finally:
        subprocess.run(['docker','stop','rcd-controller','rcd-ids','rcd-lab'],capture_output=True,check=False)
    print('CAP4000_GUARD98_VALIDATION_WORKFLOW_COMPLETE',flush=True)


if __name__=='__main__':
    main()
