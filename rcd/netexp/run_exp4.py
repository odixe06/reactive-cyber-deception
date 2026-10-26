"""Exp4 (paper §4.5): the Exp1 '1 Attacker' case on Raspberry Pi 4-class resources.

No physical Pi (user decision 2026-10-21): the controller container gets a cgroup budget
modelled on a Pi 4 (4 GB RAM; one Cortex-A72 1.5 GHz core ~ RPI_CPU_FRACTION of one host core for
the single-threaded Ryu loop). A short CFS period keeps throttling bursts small.
IDS/OVS remain outside that budget; this is not a whole-Pi resource measurement.

    python -m rcd.netexp.run_exp4 --reps 3
    python -m rcd.netexp.analyze_exp1 --root results/official/exp4
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .run_exp1 import ROOT, run_one

RPI_CPU_FRACTION = 0.30      # assumption, see docs/deviations.md N7
CFS_PERIOD_US = 10_000
RPI_ENV = {"CONTROLLER_CPU_PERIOD": str(CFS_PERIOD_US),
           "CONTROLLER_CPU_QUOTA": str(int(CFS_PERIOD_US * RPI_CPU_FRACTION)),
           "CONTROLLER_MEM": "4g"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--count", type=int, default=120, help="Fig. 8 x-axis: 120 packets")
    ap.add_argument("--saturators", type=int, default=10, help="Pi saturates with less load than Exp1 (30)")
    ap.add_argument("--out", type=Path, default=ROOT / "results/official/exp4")
    a = ap.parse_args()
    for rep in range(1, a.reps + 1):
        for env_name in ("nosat", "sat"):
            run_one("one", env_name, rep, a.count, a.saturators, 0, a.out, extra_env=RPI_ENV)


if __name__ == "__main__":
    main()
