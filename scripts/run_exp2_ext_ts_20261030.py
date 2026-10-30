"""Exp2 more N for the official-choice decision + TSval wall-clock trial (2026-10-30), rotated per rep.

reps 4-8 of p4_restore_exp2_20261030 (same images/snapshot/config): blocking_ack_cold and async_restore -> N=8.
New arms, reps 1-3: blocking_ack_ts (official blocking_ack + ts_wallclock) and async_restore_ts.
"""
from rcd.netexp.run_exp2 import ROOT, run_one

root = ROOT / "results/trial/pipeline/p4_restore_exp2_20261030"
IMAGE = "/work/lab/images/victim-no-honeydata-rtcsync-v2.qcow2"
RESTORE = {"RCD_CLONE_RESTORE": "/work/lab/images/restore/exp2-rtcsync-v2"}
TS = {"blocking_ack": "exp2_blocking_ack_ts.yaml", "async": "exp2_ts.yaml"}
plan = []
for rep in range(4, 9):
    arms = [("blocking_ack", "blocking_ack_cold", None, False), ("async", "async_restore", RESTORE, False)]
    plan += [(rep, a) for a in (arms if rep % 2 else arms[::-1])]
    if rep <= 6:
        ts = [("blocking_ack", "blocking_ack_ts", None, True), ("async", "async_restore_ts", RESTORE, True)]
        plan += [(rep - 3, a) for a in (ts if rep % 2 else ts[::-1])]
for rep, (mode, arm, env, ts) in plan:
    run = run_one(mode, rep, 125, root / arm, extra_env={"RCD_CONFIG": TS[mode]} if ts else None,
                  golden_image=IMAGE, lab_env=env)
    if not (run / "meta.json").exists():
        raise RuntimeError(f"incomplete run: {run}")
