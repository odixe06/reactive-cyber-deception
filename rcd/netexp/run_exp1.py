"""Run Exp1 cases (paper §4.2.2) with a fresh controller and IDS per run.

    python -m rcd.netexp.run_exp1 --cases one two seq --env nosat sat --reps 1
Each run lands in results/exp1/<case>_<env>_r<k>/ (client RTT CSVs, server logs, controller
events/samples, Snort post-collector PCAP, meta.json).
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[2]


def sh(cmd: str, env: dict | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, shell=True, cwd=ROOT, env={**os.environ, **(env or {})}, check=check,
                          capture_output=True, text=True)


class HostMonitor(threading.Thread):
    """Whole-machine CPU/RAM (the paper's controller ran on the same host as Mininet)."""

    def __init__(self, out: Path, period: float = 0.2):
        super().__init__(daemon=True)
        self.out, self.period, self.stop = out, period, threading.Event()

    def run(self):
        psutil.cpu_percent()
        with self.out.open("w") as fh:
            fh.write("t,host_cpu_pct,host_mem_used_mb\n")
            while not self.stop.wait(self.period):
                vm = psutil.virtual_memory()
                fh.write(f"{time.time():.3f},{psutil.cpu_percent():.1f},{(vm.total - vm.available) / 2**20:.0f}\n")
                fh.flush()


def run_one(case: str, env_name: str, rep: int, count: int, saturators: int, sat_interval: float,
            out_root: Path, extra_env: dict | None = None, tag: str = "", sat_mode: str = "closed",
            sat_preload: int = 25) -> Path:
    run = out_root / f"{case}_{env_name}{tag}_r{rep}"
    if run.exists():
        shutil.rmtree(run)
    (run / "controller").mkdir(parents=True)
    (run / "pcap").mkdir()
    env = {"RUN_DIR": f"./{run.relative_to(ROOT)}", "RCD_CONFIG": "exp1_seq.yaml" if case == "seq" else "exp1.yaml",
           **(extra_env or {})}
    sh("docker compose rm -sf controller ids", env, check=False)
    sh("docker compose up -d --no-build lab controller ids", env)
    time.sleep(4)
    sats = saturators if env_name == "sat" else 0
    mon = HostMonitor(run / "host_samples.csv")
    mon.start()
    r = sh(f"docker exec rcd-lab python3 /work/lab/exp1.py --case {case} --count {count} "
           f"--saturators {sats} --sat-interval {sat_interval} --sat-mode {sat_mode} --sat-preload {sat_preload} --out /work/{run.relative_to(ROOT)}", env, check=False)
    mon.stop.set()
    (run / "lab_stdout.txt").write_text(r.stdout + r.stderr)
    sh("docker compose stop controller ids", env, check=False)
    sh(f"docker exec rcd-lab chown -R {os.getuid()}:{os.getgid()} /work/{run.relative_to(ROOT)}", check=False)
    print(f"{run.name}: exit={r.returncode}", flush=True)
    return run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", nargs="+", default=["one", "two", "seq"])
    ap.add_argument("--env", nargs="+", default=["nosat", "sat"])
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--count", type=int, default=300)
    ap.add_argument("--saturators", type=int, default=20)
    ap.add_argument("--sat-interval", type=float, default=0.01)
    ap.add_argument("--out", type=Path, default=ROOT / "results/exp1")
    a = ap.parse_args()
    for rep in range(1, a.reps + 1):
        for env_name in a.env:
            for case in a.cases:
                run_one(case, env_name, rep, a.count, a.saturators, a.sat_interval, a.out)


if __name__ == "__main__":
    main()
