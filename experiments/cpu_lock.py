"""Refuse a measurement unless scripts/lock_cpus.sh is active and the containers sit in rcd.slice."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

HOST_CPUS = "0-1,8-15"


def verify_cpu_lock(run: Path, parents_allowed=frozenset({"rcd.slice"})) -> None:
    host = {u: Path(f"/sys/fs/cgroup/{u}/cpuset.cpus.effective").read_text().strip()
            for u in ("system.slice", "user.slice", "init.scope")}
    parents = {r["Name"]: r["HostConfig"]["CgroupParent"] for r in json.loads(
        subprocess.check_output(["docker", "inspect", "rcd-controller", "rcd-lab", "rcd-ids"], text=True))}
    reserved = Path("/sys/fs/cgroup/rcd.slice/cpuset.cpus.effective").read_text().strip()
    memory_min = int(Path("/sys/fs/cgroup/rcd.slice/memory.min").read_text())
    memory_max = Path("/sys/fs/cgroup/rcd.slice/memory.max").read_text().strip()
    memory_swap_max = Path("/sys/fs/cgroup/rcd.slice/memory.swap.max").read_text().strip()
    partition = Path("/sys/fs/cgroup/rcd.slice/cpuset.cpus.partition").read_text().strip()
    exclusive = Path("/sys/fs/cgroup/rcd.slice/cpuset.cpus.exclusive.effective").read_text().strip()
    irq_default = int(Path("/proc/irq/default_smp_affinity").read_text().strip().replace(",", ""), 16)
    workqueue = int(Path("/sys/devices/virtual/workqueue/cpumask").read_text().strip().replace(",", ""), 16)
    irq_affinity = {p.parent.name: p.read_text().strip()
                    for p in sorted(Path("/proc/irq").glob("[0-9]*/smp_affinity_list"))}
    snapshot = {"host": host, "cgroup_parent": parents, "reserved_cpus": reserved,
                "memory_min_bytes": memory_min, "memory_max_bytes": memory_max,
                "memory_swap_max_bytes": memory_swap_max, "irq_default_mask": irq_default, "workqueue_mask": workqueue,
                "cpu_partition": partition, "exclusive_cpus_effective": exclusive,
                "irq_affinity": irq_affinity}
    (run / "cpu_lock.json").write_text(json.dumps(snapshot, indent=2) + "\n")
    if (set(host.values()) != {HOST_CPUS} or not set(parents.values()) <= set(parents_allowed)
            or reserved != "2-7" or memory_min != 9 * 2**30
            or memory_max != str(9 * 2**30) or memory_swap_max != "0"
            or partition not in ("member", "root")
            or exclusive != ("2-7" if partition == "root" else "")
            or irq_default != 0xff03 or workqueue != 0xff03):
        raise RuntimeError(f"CPU lock not active: {snapshot}")
    before = run / "cpu_lock_before_workload.json"
    if before.exists() and json.loads(before.read_text()) != snapshot:
        raise RuntimeError("CPU/IRQ lock changed during workload; preserve this attempt and stop for audit")
