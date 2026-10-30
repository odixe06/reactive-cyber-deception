"""P1 end-to-end (2026-10-30): controller sends op_id and retries with it; full Exp2 blocking_ack, 3 reps per arm, rotated.

control       official blocking_ack config, manager without guards
opid          controller op_id, manager RCD_CLONE_ADMISSION=full
fault_orig    controller op_id + forced client timeouts [1 s, 1 s, 200 s], manager without guards (ignores op_id)
fault_full    same forced timeouts, manager RCD_CLONE_ADMISSION=full
Clones still alive at the end (instances.json) count spawns; admission.jsonl is copied from the lab runtime.
"""
import subprocess

from rcd.netexp.run_exp2 import ROOT, run_one

root = ROOT / "results/trial/pipeline/p1_opid_exp2_20261030"
FULL = {"RCD_CLONE_ADMISSION": "full", "PYTHONPATH": "/work"}
ARMS = [("control", None, None), ("opid", "exp2_blocking_ack_opid.yaml", FULL),
        ("fault_orig", "exp2_blocking_ack_opid_fault.yaml", None),
        ("fault_full", "exp2_blocking_ack_opid_fault.yaml", FULL)]
for rep in range(1, 4):
    for arm, config, lab_env in ARMS[rep - 1:] + ARMS[:rep - 1]:
        subprocess.run("docker exec rcd-lab rm -f /var/lib/rcd-vms/admission.jsonl", shell=True)
        run = run_one("blocking_ack", rep, 125, root / arm, extra_env={"RCD_CONFIG": config} if config else None,
                      lab_env=lab_env)
        subprocess.run(f"docker exec rcd-lab sh -c 'cp /var/lib/rcd-vms/admission.jsonl /work/{run.relative_to(ROOT)}/ "
                       f"2>/dev/null; chown -R 1000:1000 /work/{run.relative_to(ROOT)}'", shell=True)
        if not (run / "meta.json").exists():
            raise RuntimeError(f"incomplete run: {run}")
