"""P4d honeydata pool, full Exp2 (2026-10-30): async restore whose clone takes a set generated before the alert.

Same set-up as run_p4_honeydata_exp2_20261030.py (restore_hd arm). The pool for rep k holds one set: the Gemini
combo files that restore_hd rep k planted (clone20_files), so no new LLM call; the gate approves it again.
"""
import subprocess

from rcd.netexp.run_exp2 import ROOT, run_one

src = ROOT / "results/trial/pipeline/p4_honeydata_exp2_20261030"
exec(open(ROOT / "scripts/run_p4_honeydata_exp2_20261030.py").read().split("for rep in range")[0])  # IMAGE, RESTORE, clear_policy
POOL = "/var/lib/rcd-vms/hdpool"
for rep in range(1, 4):
    subprocess.run(f"docker exec rcd-lab sh -c 'rm -rf {POOL} && mkdir -p {POOL}/set{rep} && "
                   f"cp /work/{(src / f'restore_hd/honeydata_r{rep}/clone20_files').relative_to(ROOT)}/* {POOL}/set{rep}/'",
                   shell=True, check=True)
    clear_policy()
    run = run_one("honeydata", rep, 125, src / "restore_pool", extra_env={"HONEYDATA_METHOD": "combo"},
                  golden_image=IMAGE, lab_env={**RESTORE, "RCD_HONEYDATA_POOL": POOL})
    clear_policy()
    if not (run / "meta.json").exists():
        raise RuntimeError(f"incomplete run: {run}")
subprocess.run("docker compose stop honeydata", shell=True)
