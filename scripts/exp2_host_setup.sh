#!/bin/bash
# Exp2 host profile in one command (same lock as Exp1): sudo bash scripts/exp2_host_setup.sh
# Order: Docker -> stack containers created stopped in rcd.slice -> CPU/IRQ/RAM lock -> 3.6 GHz cap
#        -> local Kaggle budget -> exclusive root partition CPU2-7 -> read-only verification.
# Safe to rerun in the same boot: a step that is already applied and reads back correctly is skipped;
# any other state stops here for inspection. No guard is loosened, nothing is restored or retried.
set -eu
if [ "$EUID" -ne 0 ] || [ -z "${SUDO_USER:-}" ]; then echo 'Run: sudo bash scripts/exp2_host_setup.sh' >&2; exit 1; fi
cd "$(dirname "$0")/.."
MAX_MHZ=3600
step() { echo "== $*"; }

step 'Docker'
systemctl is-active --quiet docker || systemctl start docker

step 'Stack containers: stopped, cgroup parent rcd.slice'
if [ -n "$(docker ps -q --filter name='^rcd-(controller|ids|lab)$')" ]; then
  echo 'Measured stack is running; stop it first: docker stop rcd-controller rcd-ids rcd-lab' >&2; exit 1
fi
parents=$(docker inspect --format '{{.HostConfig.CgroupParent}}' rcd-controller rcd-ids rcd-lab 2>/dev/null | sort -u || true)
if [ "$parents" != rcd.slice ]; then
  # Containers are missing or were created without experiments/compose.locked.yaml: recreate, do not start.
  sudo -u "$SUDO_USER" python3 -B - <<'EOF'
import os, subprocess
from pathlib import Path
from experiments.exp2.baseline.prepare_source import prepare
from experiments.exp2.study import environment, write_configs
prepare(); write_configs()
run = Path("data/cache/exp2-host-setup")
for name in ("pcap", "controller"):
    (run / name).mkdir(parents=True, exist_ok=True)
env = {**os.environ, **environment("rebuild_control"), "RUN_DIR": f"./{run}"}
subprocess.run("docker compose create --force-recreate --no-build lab controller ids", shell=True, env=env, check=True)
EOF
  echo 'recreated with the locked Compose profile'
else
  echo 'already in rcd.slice'
fi

step 'CPU/IRQ/RAM lock'
partition=$(cat /sys/fs/cgroup/rcd.slice/cpuset.cpus.partition 2>/dev/null || echo absent)
if [ "$partition" = root ]; then echo 'partition already root: lock kept as is'; else bash scripts/lock_cpus.sh; fi

step "Frequency ceiling CPU2-7 = ${MAX_MHZ} MHz"
if [ -e /run/rcd-exp1-cpu-frequency.json ]; then
  for n in 2 3 4 5 6 7; do
    if [ "$(cat /sys/devices/system/cpu/cpu$n/cpufreq/scaling_max_freq)" != "${MAX_MHZ}000" ]; then
      echo "Snapshot exists but CPU$n ceiling differs; inspect /run/rcd-exp1-cpu-frequency.json" >&2; exit 1
    fi
  done
  echo 'already applied in this boot'
else
  python3 scripts/exp1_cpu_frequency.py apply --max-mhz "$MAX_MHZ"
fi

step 'Local Kaggle budget'
python3 scripts/exp1_kaggle_budget.py apply

step 'Exclusive root partition CPU2-7'
if [ -e /run/rcd-exp1-scheduler-partition.json ]; then
  if [ "$(cat /sys/fs/cgroup/rcd.slice/cpuset.cpus.partition)" != root ] ||
     [ "$(cat /sys/fs/cgroup/rcd.slice/cpuset.cpus.exclusive.effective)" != 2-7 ]; then
    echo 'Snapshot exists but partition differs; inspect /run/rcd-exp1-scheduler-partition.json' >&2; exit 1
  fi
  echo 'already applied in this boot'
else
  python3 scripts/exp1_scheduler_partition.py apply
fi

step 'Verification (read-only)'
python3 -B - <<'EOF'
import json, tempfile
from pathlib import Path
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.host_policy import verify_host_policy
with tempfile.TemporaryDirectory(prefix="rcd-exp2-setup-") as tmp:
    verify_cpu_lock(Path(tmp))
    verify_host_policy(Path(tmp), "exp2_host_setup")
    lock = json.loads((Path(tmp) / "cpu_lock.json").read_text())
if lock["cpu_partition"] != "root" or lock["exclusive_cpus_effective"] != "2-7":
    raise SystemExit(f"Partition is not root/2-7: {lock['cpu_partition']} {lock['exclusive_cpus_effective']}")
print("EXP2_HOST_READY: CPU2-7 root exclusive, 3.6 GHz, AC/Performance policy, containers in rcd.slice")
EOF
