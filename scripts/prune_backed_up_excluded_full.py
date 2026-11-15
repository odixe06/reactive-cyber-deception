"""Delete only backed-up excluded run/admission files; preserve official evidence."""
import hashlib
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

META = ROOT / 'docs/operation/backup-20261115-full'
BASE = ROOT / 'results/official/exp1_spe'
NAMES = ['full_ablation_kernel43_3600_20261114', 'full_ablation_resume4_kernel43_3600_20261114', 'full_ablation_resume10_kernel43_3600_20261114']
roots = [BASE / n for n in NAMES]
selected = json.loads((roots[-1] / 'analysis/selected_raw_sha256.json').read_text())
run_dirs = [ (ROOT / name).parent for name in selected if name.endswith('/meta.json') ]
assert len(run_dirs) == 640 and len(set(run_dirs)) == 640
keep = []
for run in run_dirs:
    root = next(r for r in roots if run.is_relative_to(r))
    branch, workload, arm, run_name = run.relative_to(root).parts
    block = int(run_name.rsplit('_r', 1)[1])
    keep.extend([run, root / 'admission' / f'b{block:02d}_{workload}_{branch}_{arm}'])
assert all(run.is_dir() for run in run_dirs)
keep = set(keep)
tracked = set(subprocess.check_output(['git', '-C', str(ROOT), 'ls-files', '-z']).decode().split('\0'))
remote = json.loads(subprocess.check_output(['gh','api','repos/odixe06/reactive-cyber-deception/releases/tags/backup-2026-11-15-spe-full']))
assets = {a['name']: a for a in remote['assets']}
report = {'official_runs_retained': 640, 'roots': []}
report_path = META / ('excluded-prune-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '.json')
for root in roots:
    receipt_path = META / (root.name + '.receipt.json')
    if not receipt_path.exists():
        print('WAIT_BACKUP', root.name, flush=True)
        continue
    receipt = json.loads(receipt_path.read_text())
    for a in receipt['assets'] + [receipt['manifest']]:
        actual = assets[a['name']]
        assert actual['digest'] == 'sha256:' + a['sha256'] and actual['size'] == a['size']
    inventory = json.loads((META / (root.name + '.files.json')).read_text())
    candidates = []
    for name, expected in inventory.items():
        path = ROOT / name
        rel = path.relative_to(root)
        if rel.parts[0] not in ('full','noA','noD','noO','admission'):
            continue  # Retain shared source, campaign metadata and reports.
        if name in tracked or any(parent in keep for parent in path.parents):
            continue
        if not path.exists():
            continue
        h = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(8*1024*1024), b''):
                h.update(chunk)
        assert h.hexdigest() == expected, name
        candidates.append({'path':name,'sha256':expected,'bytes':path.stat().st_size})
    entry = {'root': str(root.relative_to(ROOT)), 'files': candidates, 'deleted': '--apply' in sys.argv}
    report['roots'].append(entry)
    # Persist exact deletion intent before unlinking.
    report_path.write_text(json.dumps(report, indent=1) + '\n')
    if '--apply' in sys.argv:
        for item in candidates:
            (ROOT / item['path']).unlink()
    print('EXCLUDED_PRUNE', root.name, len(candidates), sum(c['bytes'] for c in candidates), entry['deleted'], flush=True)
assert all((ROOT / name).is_file() for name in selected)
print('OFFICIAL_640_RETAINED', flush=True)
