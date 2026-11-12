"""Run authorized replacement18, then audit combined120; stop on first error."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
PARENT = ROOT / 'results/official/exp1_spe/baseline_b1_kernel43_3600_20261112'

scripts = {name: hashlib.sha256((OUT / name).read_bytes()).hexdigest()
           for name in ('pipeline.py', 'audit_completion.py')}
(OUT / 'pipeline_source_hashes.json').write_text(json.dumps(scripts, indent=2) + '\n')
subprocess.run([sys.executable, '-B', '-u', '-m', 'experiments.exp1_spe.baseline_campaign',
                '--continue-from', str(PARENT), '--allow-reboot', '--out', str(OUT)], cwd=ROOT, check=True)
assert all(hashlib.sha256((OUT / name).read_bytes()).hexdigest() == expected
           for name, expected in scripts.items()), 'Pipeline/auditor source changed'
subprocess.run([sys.executable, '-B', '-u', str(OUT / 'audit_completion.py')], cwd=ROOT, check=True)
assert json.loads((OUT / 'raw_audit.json').read_text())['status'] == 'PASS'
assert json.loads((OUT / 'numeric_audit.json').read_text())['status'] == 'PASS'
print('EXP1_SPE_REPLACEMENT18_AND_AUDIT120_COMPLETE', flush=True)
