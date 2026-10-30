"""P6b online (2026-10-30): stealth monitor inside the Exp1 TLS proxy run, rollback on alarm. H2, 45 s,
same set-up as h2_loadcalibration_20261027/control52 (FQ 52 Mbit/s, single segment, 16 streams).

control        alert logged, no redirect; monitor decides on the placebo event (false-alarm arm)
redirect       real CRIU handover; alarm -> CRIU back to the victim
redirect_sw5   + U(0, 5 us) added to monitored post-handover timestamps (software positive control)
redirect_net50 + netem 50 us +- 50 us on the honey link after handover (physical positive control)
Threshold 0.1525 = max r of the 12 offline placebo flows at the frontend tap (stealth_monitor_20261030).
"""
from pathlib import Path

from rcd.netexp.run_exp1_tls import run_one

OUT = Path("results/trial/exp1_tls/p6b_online_20261030")
THR = 0.15254237288135594
BASE = "exp1_tls_proxy.py --packet-diagnostics --fq-source-only --single-segment --h2-fq-mbps 52"
ARMS = [("control", "exp1_tls_proxy_fast_ctrl.yaml", f"--stealth-monitor {THR}"),
        ("redirect", "exp1_tls_proxy_fast.yaml", f"--stealth-monitor {THR} --monitor-action rollback"),
        ("redirect_sw5", "exp1_tls_proxy_fast.yaml", f"--stealth-monitor {THR} --monitor-action rollback --monitor-jitter-us 5"),
        ("redirect_net50", "exp1_tls_proxy_fast.yaml", f"--stealth-monitor {THR} --monitor-action rollback --inject-jitter-us 50")]
for rep in [1, 2, 3]:
    for arm, config, extra in ARMS[rep - 1:] + ARMS[:rep - 1]:
        run = run_one("h2", rep, 45, OUT / arm, config, f"{BASE} {extra}", 16, False, False, True)
        if not (run / "meta.json").exists():
            raise RuntimeError(f"incomplete run: {run}")
