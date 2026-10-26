"""Three paired full Exp2 runs: default buffering versus splitting genuine ACKs while cloning."""
from rcd.netexp.run_exp2 import ROOT, run_one

root = ROOT / "results/trial/exp2/ack_during_clone_20261026"
for rep in range(1, 4):
    for mode in (["control", "treatment"] if rep % 2 else ["treatment", "control"]):
        config = "exp2_blocking_ack.yaml" if mode == "treatment" else "exp2_blocking.yaml"
        run = run_one("blocking", rep, 125, root / mode, extra_env={"RCD_CONFIG": config})
        if not (run / "meta.json").exists():
            raise RuntimeError(f"incomplete run: {run}")
