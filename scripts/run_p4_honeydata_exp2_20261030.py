"""P4 + live LLM honeydata, full Exp2 (2026-10-30): async coldboot vs async restore, 3 reps each, rotated.

Both arms: exp2_honeydata.yaml (async, pillar C, honeydata on), Gemini flash-lite live with HONEYDATA_METHOD=combo,
P1 full + P2 gate + P3 policy, image victim-golden-restore-id.qcow2 (victim and clones). The restore arm resumes
golden-wiped-id-v1 with per-clone identity and gets the approved files on a hot-plugged disk.
"""
import subprocess

from rcd.netexp.run_exp2 import ROOT, run_one

root = ROOT / "results/trial/pipeline/p4_honeydata_exp2_20261030"
IMAGE = "/work/lab/images/victim-golden-restore-id.qcow2"
GUARDS = {"RCD_CLONE_ADMISSION": "full", "RCD_ARTIFACT_GATE": "1", "RCD_MGMT_POLICY": "1", "PYTHONPATH": "/work"}
RESTORE = {**GUARDS, "RCD_CLONE_RESTORE": "/work/lab/images/restore/golden-wiped-id-v1", "RCD_RESTORE_IDENTITY": "1"}
ARMS = [("cold_hd", GUARDS), ("restore_hd", RESTORE)]
RULES = ["INPUT -i mgmt0 -j DROP", "INPUT -i mgmt0 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
         "FORWARD -i mgmt0 -j DROP", "FORWARD -o mgmt0 -j DROP"]


def clear_policy():
    for tool in ("iptables", "ip6tables"):
        for rule in RULES:
            while subprocess.run(f"docker exec rcd-lab {tool} -D {rule}", shell=True, capture_output=True).returncode == 0:
                pass


for rep in range(1, 4):
    for arm, env in (ARMS if rep % 2 else ARMS[::-1]):
        clear_policy()
        run = run_one("honeydata", rep, 125, root / arm, extra_env={"HONEYDATA_METHOD": "combo"},
                      golden_image=IMAGE, lab_env=env)
        clear_policy()
        if not (run / "meta.json").exists():
            raise RuntimeError(f"incomplete run: {run}")
subprocess.run("docker compose stop honeydata", shell=True)
