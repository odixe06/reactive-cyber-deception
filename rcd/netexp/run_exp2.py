"""Run Exp2 (paper §4.3): redirection + KVM copy on-demand, fresh controller and IDS per run.

    python -m rcd.netexp.run_exp2 --modes async blocking --reps 3 --count 400
    python -m rcd.netexp.analyze_exp2
Needs the golden image: docker exec rcd-lab bash /work/lab/vm/build_golden.sh
"""
from __future__ import annotations

import argparse
import os
import shutil
import time
from pathlib import Path

from .run_exp1 import ROOT, HostMonitor, sh

CONFIG = {"async": "exp2.yaml", "blocking": "exp2_blocking.yaml", "honeydata": "exp2_honeydata.yaml"}


def run_one(mode: str, rep: int, count: int, out_root: Path, extra_env: dict | None = None, tag: str = "") -> Path:
    run = out_root / f"{mode}{tag}_r{rep}"
    if run.exists():
        shutil.rmtree(run)
    (run / "controller").mkdir(parents=True)
    (run / "pcap").mkdir()
    env = {"RUN_DIR": f"./{run.relative_to(ROOT)}", "RCD_CONFIG": CONFIG[mode], **(extra_env or {})}
    sh("docker compose rm -sf controller ids", env, check=False)
    sh("docker compose up -d --no-build lab controller ids" + (" honeydata" if mode == "honeydata" else ""), env)
    time.sleep(4)
    mon = HostMonitor(run / "host_samples.csv")
    mon.start()
    r = sh(f"docker exec rcd-lab python3 /work/lab/exp2.py --count {count} --out /work/{run.relative_to(ROOT)}",
           env, check=False)
    mon.stop.set()
    (run / "lab_stdout.txt").write_text(r.stdout + r.stderr)
    sh("docker compose stop controller ids", env, check=False)
    sh(f"docker exec rcd-lab chown -R {os.getuid()}:{os.getgid()} /work/{run.relative_to(ROOT)}", check=False)
    print(f"{run.name}: exit={r.returncode}", flush=True)
    return run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modes", nargs="+", default=["async", "blocking"])
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--count", type=int, default=400)
    ap.add_argument("--out", type=Path, default=ROOT / "results/exp2")
    a = ap.parse_args()
    for rep in range(1, a.reps + 1):
        for mode in a.modes:
            run_one(mode, rep, a.count, a.out)


if __name__ == "__main__":
    main()
