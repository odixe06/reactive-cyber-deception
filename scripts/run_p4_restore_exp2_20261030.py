"""P4 full Exp2: blocking_ack coldboot vs async coldboot vs async + snapshot restore, 3 reps each, rotated.
Same rtcsync-v2 image in every arm (clock step after resume); 2048 MiB/1 vCPU, no LLM, 125 packets."""
from rcd.netexp.run_exp2 import ROOT, run_one

root = ROOT / "results/trial/pipeline/p4_restore_exp2_20261030"
IMAGE = "/work/lab/images/victim-no-honeydata-rtcsync-v2.qcow2"
RESTORE = {"RCD_CLONE_RESTORE": "/work/lab/images/restore/exp2-rtcsync-v2"}
ARMS = [("blocking_ack", "blocking_ack_cold", None), ("async", "async_cold", None), ("async", "async_restore", RESTORE)]
for rep in range(1, 4):
    order = ARMS[rep - 1:] + ARMS[:rep - 1]
    for mode, arm, env in order:
        run = run_one(mode, rep, 125, root / arm, golden_image=IMAGE, lab_env=env)
        if not (run / "meta.json").exists():
            raise RuntimeError(f"incomplete run: {run}")
