"""Push the four authorized Qwen jobs once and record every successful launch."""
from pathlib import Path
from datetime import datetime
import json
import subprocess
import sys

root=Path(__file__).resolve().parents[4]
trial=Path(__file__).resolve().parent
manifest_path=trial/'experiment.json'
manifest=json.loads(manifest_path.read_text())
ledger=root/'docs/operation/kaggle-runs.md'
for job in manifest['jobs']:
    if job.get('pushed_at'):
        print('already pushed',job['kernel'],flush=True)
        continue
    owner,slug=job['kernel'].split('/')
    stamp=datetime.now().astimezone().isoformat(timespec='seconds')
    result=subprocess.run([sys.executable,'scripts/kaggle/kaggle_as.py',owner,'--',str(Path(sys.executable).parent/'kaggle'),'kernels','push','-p',job['build_dir']],cwd=root,capture_output=True,text=True,timeout=120)
    (trial/f'push_{slug}.log').write_text(result.stdout+result.stderr)
    print(job['kernel'],result.returncode,result.stdout.strip(),flush=True)
    if result.returncode:
        raise SystemExit(result.returncode)
    job.update(pushed_at=stamp,push_returncode=0,status='PUSHED')
    manifest_path.write_text(json.dumps(manifest,indent=2))
    row=f"| `{job['kernel']}` | {stamp} | Qwen3-8B {job['strategy']}, shard{job['shard'][0]}/2, 500ID/run ×2; guard{job['budget_min']}min | PUSHED | `{job['output_dir']}/` → `results/trial/exp3/qwen3_full_20261026/` |\n"
    text=ledger.read_text();marker='|---|---|---|---|---|\n'
    ledger.write_text(text.replace(marker,marker+row,1))
