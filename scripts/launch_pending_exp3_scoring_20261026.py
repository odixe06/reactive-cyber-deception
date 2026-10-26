"""Push the two authorized scoring kernels once, with quota/READY checks and ledger."""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/kaggle"))
from kaggle_account import account_quota

os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]
owner = "accanniez"
paths = [ROOT / "results/trial/exp3" / name / "scoring_build.json"
         for name in ["qwen3_full_20261026", "constrained_json_20261026"]]
previous = json.loads((paths[0].parent / "scoring_previous_status.json").read_text())
assert all(row["status"] == "COMPLETE" for row in previous)
quota = account_quota(owner)
assert quota["gpu_reserved"] == 0 and quota["gpu_left"] >= 2, quota
for path in paths:
    job = json.loads(path.read_text())
    if job.get("pushed_at"):
        print("already pushed", job["kernel"], flush=True)
        continue
    (path.parent / "scoring_quota.json").write_text(json.dumps(quota, indent=2))
    prefix = [sys.executable, str(ROOT / "scripts/kaggle/kaggle_as.py"), owner, "--", "kaggle"]
    status = subprocess.run(prefix + ["datasets", "status", job["dataset"]],
                            cwd=ROOT, capture_output=True, text=True, timeout=90)
    (path.parent / "scoring_dataset_status.log").write_text(status.stdout + status.stderr)
    assert status.returncode == 0 and "ready" in status.stdout.lower(), status.stdout
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    result = subprocess.run(prefix + ["kernels", "push", "-p", job["build_dir"]],
                            cwd=ROOT, capture_output=True, text=True, timeout=120)
    (path.parent / "scoring_push.log").write_text(result.stdout + result.stderr)
    print(job["kernel"], result.returncode, result.stdout.strip(), flush=True)
    if result.returncode:
        raise SystemExit(result.returncode)
    job.update(pushed_at=stamp, push_returncode=0, status="PUSHED")
    path.write_text(json.dumps(job, indent=2))
    ledger = ROOT / "docs/operation/kaggle-runs.md"
    marker = "|---|---|---|---|---|\n"
    row = (f"| `{job['kernel']}` | {stamp} | Chấm output cũ: 2×{job['require']}, "
           f"{len(job['models'])} phương án/run; guard{job['budget_min']}min | PUSHED | "
           f"`{job['output_dir']}/` → `{path.parent.relative_to(ROOT)}/` |\n")
    ledger.write_text(ledger.read_text().replace(marker, marker + row, 1))
