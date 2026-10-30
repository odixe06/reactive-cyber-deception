"""Three paired full Exp2 runs: official blocking_ack versus blocking_ack with P1 full + P2 gate + P3 policy."""
import subprocess

from rcd.netexp.run_exp2 import ROOT, run_one

root = ROOT / "results/trial/pipeline/exp2_guarded_20261030"
GUARDS = {"RCD_CLONE_ADMISSION": "full", "RCD_CLONE_BUDGET": "2", "RCD_ARTIFACT_GATE": "1",
          "RCD_MGMT_POLICY": "1", "PYTHONPATH": "/work"}
RULES = ["INPUT -i mgmt0 -j DROP", "INPUT -i mgmt0 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
         "FORWARD -i mgmt0 -j DROP", "FORWARD -o mgmt0 -j DROP"]


def clear_policy():
    """P3 rules live in the lab netns; remove them so a control run never inherits them."""
    for tool in ("iptables", "ip6tables"):
        for rule in RULES:
            while subprocess.run(f"docker exec rcd-lab {tool} -D {rule}", shell=True, capture_output=True).returncode == 0:
                pass
    left = subprocess.run("docker exec rcd-lab sh -c 'iptables -S; ip6tables -S' | grep -c mgmt0", shell=True,
                          capture_output=True, text=True).stdout.strip()
    assert left == "0", f"mgmt0 rules still present: {left}"


for rep in range(1, 4):
    for arm in (["control", "guarded"] if rep % 2 else ["guarded", "control"]):
        clear_policy()
        run = run_one("blocking_ack", rep, 125, root / arm, lab_env=GUARDS if arm == "guarded" else None)
        clear_policy()
        if not (run / "meta.json").exists():
            raise RuntimeError(f"incomplete run: {run}")
