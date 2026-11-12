"""Read-only compatibility check before the owner-authorized third-root resume."""
import datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path.cwd()))
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.run import ROOT, continuation_first_rep, platform_state, verify_resource_profile
from experiments.exp1.host_policy import verify_host_policy

root = Path(__file__).resolve().parent
parent = ROOT / 'results/official/exp1/ablation_tstar_h_l_resume_20261111'
old = json.loads((parent / 'manifest.json').read_text())
assert not (root / 'manifest.json').exists(), 'Fresh root required'
assert subprocess.run(['pgrep', '-x', 'bpftrace'], capture_output=True).returncode == 1, 'Stop diagnostic tracer before official measurement'
watch = json.loads(Path('/home/odixe/.codex/long-jobs/jobs/rcd-exp1-frequency-passive-watch1h-v2-20261111/state.json').read_text())
assert watch['status'] in ('succeeded', 'failed', 'cancelled'), 'Diagnostic observer still active'
gpu = subprocess.check_output(['nvidia-smi', '--query-compute-apps=pid,process_name,used_gpu_memory', '--format=csv,noheader'], text=True)
assert not gpu.strip(), 'GPU compute process still active'
policy = verify_host_policy(root, 'prelaunch')
verify_cpu_lock(root)
profile = json.loads((root / 'cpu_lock.json').read_text())
verify_resource_profile(root, profile, 'prelaunch')
images = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-lab', 'rcd-ids'], text=True))
assert not any(r['State']['Running'] for r in images), 'Measured stack already running'
current = {**old, 'host_policy': policy, 'resource_profile': profile,
           'measurement_guard': json.loads((ROOT / 'experiments/measurement_limits.json').read_text()),
           'kernel': os.uname().release, 'host_python': sys.version,
           'host_packages': {n: importlib.metadata.version(n) for n in old['host_packages']},
           'images': {r['Name']: r['Image'] for r in images},
           'clocksource': Path('/sys/devices/system/clocksource/clocksource0/current_clocksource').read_text().strip(),
           'source_hashes': {n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest() for n in old['source_hashes']}}
assert current['source_hashes'] == old['source_hashes'], 'Source changed since second root'
next_rep, _ = continuation_first_rep(parent, current)
assert next_rep == 10
subprocess.run([sys.executable, '-B', str(root / 'verify_artifacts.py'), '--prefix-only'], check=True)
receipt = {'status': 'PASS', 'verified_at': datetime.datetime.now().astimezone().isoformat(),
           'first_rep': next_rep, 'last_rep': 20, 'retained_runs': 378, 'new_runs_planned': 462,
           'target_total_runs': 840, 'source_snapshots_verified': len(current['source_hashes']),
           'exact_resource_policy_environment_match': True, 'gpu_compute_processes': gpu,
           'tracer_stopped': True, 'observer_status': watch['status'],
           'owner_confirmed_tracer_and_heavy_GPU_stopped': True,
           'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
           'platform': platform_state(), 'current_compatibility': current,
           'parent_manifest_sha256': hashlib.sha256((parent / 'manifest.json').read_bytes()).hexdigest(),
           'helpers_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'preflight.py', root/'verify_artifacts.py', root/'run.sh')}}
(root/'resume_preflight.json').write_text(json.dumps(receipt, indent=2)+'\n')
print('RESUME462_PREFLIGHT_PASS', flush=True)
