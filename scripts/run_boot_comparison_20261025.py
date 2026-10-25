"""Three interleaved full Exp2 baseline/optimized pairs, retaining every trial."""
import json
from pathlib import Path

from rcd.netexp.run_exp2 import run_one


for rep in range(1, 4):
    branches = [("boot_profile", "/work/lab/images/victim-golden.qcow2"),
                ("no_honeydata_wait", "/work/lab/images/victim-no-honeydata.qcow2")]
    if rep % 2 == 0:
        branches.reverse()
    for name, golden in branches:
        run = run_one("blocking", rep, 125, Path(f"results/trial/exp2/{name}_20261025/full"),
                      golden_image=golden)
        if not (run / "meta.json").exists():
            raise RuntimeError(f"incomplete trial: {run}")
        print(json.dumps({"branch": name, "rep": rep, "complete": True}), flush=True)
