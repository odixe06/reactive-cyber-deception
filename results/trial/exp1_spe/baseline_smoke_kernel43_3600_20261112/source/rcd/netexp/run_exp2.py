"""Run Exp2 (paper §4.3): redirection + KVM copy on-demand, fresh controller and IDS per run.

    python -m rcd.netexp.run_exp2 --modes async blocking --reps 3 --count 400
    python -m rcd.netexp.analyze_exp2
Default selects the improved blocking_ack cohort; blocking retains original buffering.
Needs the golden image: docker exec rcd-lab bash /work/lab/vm/build_golden.sh
"""
from __future__ import annotations

import argparse
import os
import shlex
from pathlib import Path

from .run_exp1 import ROOT, HostMonitor, fresh_run_dir, sh, start_stack

CONFIG = {"async": "exp2.yaml", "blocking": "exp2_blocking.yaml", "blocking_ack": "exp2_blocking_ack.yaml",
          "honeydata": "exp2_honeydata.yaml"}
OFFICIAL = ROOT / "results/official/exp2/ack_during_clone"
EXP2_GOLDEN = "/work/lab/images/victim-no-honeydata.qcow2"


def run_one(mode: str, rep: int, count: int, out_root: Path, extra_env: dict | None = None, tag: str = "",
            golden_image: str | None = None, direct_boot_dir: str | None = None,
            lab_env: dict | None = None) -> Path:
    run = out_root.resolve() / f"{mode}{tag}_r{rep}"
    if golden_image is None and mode in ("blocking", "blocking_ack"):
        golden_image = EXP2_GOLDEN
    if not fresh_run_dir(run):
        return run
    env = {"RUN_DIR": f"./{run.relative_to(ROOT)}", "RCD_CONFIG": CONFIG[mode], **(extra_env or {})}
    if not start_stack(run, env, "lab controller ids" + (" honeydata" if mode == "honeydata" else "")):
        return run
    mon = HostMonitor(run / "host_samples.csv")
    mon.start()
    vm_env = f"-e RCD_GOLDEN_IMAGE={shlex.quote(golden_image)} " if golden_image else ""
    if direct_boot_dir:
        vm_env += f"-e RCD_VM_DIRECT_BOOT={shlex.quote(direct_boot_dir)} "
    for k, v in (lab_env or {}).items():  # e.g. opt-in clone_manager guards (P1-P3, 2026-10-30)
        vm_env += f"-e {k}={shlex.quote(v)} "
    r = sh(f"docker exec {vm_env}rcd-lab python3 /work/lab/exp2.py --count {count} --out /work/{run.relative_to(ROOT)}",
           env, check=False, timeout=1200)
    mon.stop.set()
    (run / "lab_stdout.txt").write_text(r.stdout + r.stderr)
    sh("docker compose stop controller ids", env, check=False)
    sh(f"docker exec rcd-lab chown -R {os.getuid()}:{os.getgid()} /work/{run.relative_to(ROOT)}", check=False)
    print(f"{run.name}: exit={r.returncode}", flush=True)
    return run


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modes", nargs="+", default=["blocking_ack"], help="blocking_ack = selected ACK-splitting improvement; blocking = original buffering")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--count", type=int, default=125, help="Fig. 5: ~125 packets")
    ap.add_argument("--out", type=Path, default=OFFICIAL)
    ap.add_argument("--golden-image", help="golden image inside lab; blocking default skips unused honeydata wait")
    a = ap.parse_args()
    for rep in range(1, a.reps + 1):
        for mode in a.modes:
            run_one(mode, rep, a.count, a.out, golden_image=a.golden_image)


if __name__ == "__main__":
    main()
