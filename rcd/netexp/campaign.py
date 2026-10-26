"""Official network campaign: every configuration interleaved rep by rep (user, 2026-10-22).

    python -m rcd.netexp.campaign --reps 100 [--tls]
Rep k runs once each: Exp1 3 cases x 2 environments (250 packets), Exp4 2 environments (120), Exp2
blocking_ack (125; selected ACK-splitting improvement), the first --legacy-reps reps also Exp1 '1 Attacker' with the handshake at the cut
(RCD_HANDSHAKE_AT_ALERT=0, tag _hscut) for comparison, and with --tls the 3 encrypted protocols, each as a
redirected run (QEMU live migration of the victim VM) and a control run where the alert is only logged
(user, 2026-10-23: Table 2 compares the two on the same windows, docs/deviations.md N14/N17). A session
of a few hours therefore yields the same number of runs for every configuration; the runners skip runs
with meta.json, so rerunning the command continues the campaign. Touch results/campaign.stop to stop
after the current run (removed on start).
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from . import run_exp1, run_exp1_tls, run_exp2
from .run_exp1 import ROOT
from .run_exp4 import RPI_ENV

STOP = ROOT / "results/campaign.stop"
TLS_SCRIPT = "exp1_tls_vm.py --profile basic"


def runs(rep: int, legacy_reps: int, tls: bool):
    """(label, thunk) for every configuration of one rep, in a fixed order."""
    for env_name in ("nosat", "sat"):
        for case in ("one", "two", "seq"):
            yield f"exp1 {case}_{env_name}", lambda c=case, e=env_name: run_exp1.run_one(
                c, e, rep, 250, 30, 0.01, ROOT / "results/official/exp1")
    for env_name in ("nosat", "sat"):
        yield f"exp4 one_{env_name}", lambda e=env_name: run_exp1.run_one(
            "one", e, rep, 120, 10, 0, ROOT / "results/official/exp4", extra_env=RPI_ENV)
    yield "exp2 blocking_ack", lambda: run_exp2.run_one("blocking_ack", rep, 125, run_exp2.OFFICIAL)
    if rep <= legacy_reps:
        for env_name in ("nosat", "sat"):
            yield f"exp1 one_{env_name}_hscut", lambda e=env_name: run_exp1.run_one(
                "one", e, rep, 250, 30, 0.01, ROOT / "results/official/exp1",
                extra_env={"RCD_HANDSHAKE_AT_ALERT": "0"}, tag="_hscut")
    if tls:
        for proto in ("ssh", "h2", "mqtt"):
            yield f"exp1_tls {proto}", lambda p=proto: run_exp1_tls.run_one(
                p, rep, 60, ROOT / "results/official/exp1_tls", script=TLS_SCRIPT)
            yield f"exp1_tls {proto} control", lambda p=proto: run_exp1_tls.run_one(
                p, rep, 60, ROOT / "results/official/exp1_tls_ctrl", config="exp1_tls_ctrl.yaml", script=TLS_SCRIPT)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--legacy-reps", type=int, default=10)
    ap.add_argument("--tls", action="store_true", help="include Exp1 encrypted protocols (VM live migration + control)")
    a = ap.parse_args()
    STOP.unlink(missing_ok=True)
    for rep in range(1, a.reps + 1):
        for label, run in runs(rep, a.legacy_reps, a.tls):
            if STOP.exists():
                print(f"{time.strftime('%H:%M:%S')} stop file found, campaign paused before rep {rep} {label}", flush=True)
                return
            t0 = time.time()
            d = run()
            print(f"{time.strftime('%H:%M:%S')} rep {rep} {label}: {time.time() - t0:.0f} s "
                  f"{'ok' if (d / 'meta.json').exists() else 'FAILED'}", flush=True)


if __name__ == "__main__":
    main()
