#!/bin/bash
# Isolate CPU2-7; protect/cap lab RAM at 9 GiB, disable lab swap until reboot. Run with the stack stopped: sudo bash scripts/lock_cpus.sh
# Undo: sudo bash scripts/lock_cpus.sh unlock (or reboot). Containers join through experiments/compose.locked.yaml.
set -eu
if [ "$EUID" -ne 0 ]; then echo 'Root required: sudo bash scripts/lock_cpus.sh' >&2; exit 1; fi
for container in rcd-controller rcd-ids rcd-lab; do
  if [ "$(docker inspect --format '{{.State.Running}}' "$container")" != false ]; then
    echo "Stop measured stack before changing resource locks: $container" >&2; exit 1
  fi
done
HOST=0-1,8-15; HOST_MASK=ff03; ALL=0-15; ALL_MASK=ffff
if [ "${1:-lock}" = unlock ]; then
  host=$ALL; mask=$ALL_MASK
  if [ -e /sys/fs/cgroup/rcd.slice/memory.min ]; then
    systemctl set-property --runtime rcd.slice MemoryMin=0 MemoryMax=infinity MemorySwapMax=infinity
  fi
  rm -f /run/systemd/system/rcd.slice
else
  host=$HOST; mask=$HOST_MASK
  printf '[Slice]\nAllowedCPUs=2-7\nMemoryMin=9G\nMemoryMax=9G\nMemorySwapMax=0\n' > /run/systemd/system/rcd.slice
fi
systemctl daemon-reload
[ "$host" = "$ALL" ] || systemctl start rcd.slice
if [ "$host" != "$ALL" ]; then
  systemctl set-property --runtime rcd.slice MemoryMin=9G MemoryMax=9G MemorySwapMax=0
  [ "$(cat /sys/fs/cgroup/rcd.slice/memory.min)" = 9663676416 ]
  [ "$(cat /sys/fs/cgroup/rcd.slice/memory.max)" = 9663676416 ]
  [ "$(cat /sys/fs/cgroup/rcd.slice/memory.swap.max)" = 0 ]
fi
for unit in system.slice user.slice init.scope; do
  if [ "$host" = "$ALL" ]; then systemctl set-property --runtime "$unit" AllowedCPUs=; else systemctl set-property --runtime "$unit" AllowedCPUs="$host"; fi
done
echo "$mask" > /proc/irq/default_smp_affinity
echo "$mask" > /sys/devices/virtual/workqueue/cpumask
moved=0; fixed=0
for f in /proc/irq/*/smp_affinity_list; do
  if echo "$host" > "$f" 2>/dev/null; then moved=$((moved + 1)); else fixed=$((fixed + 1)); fi
done
echo "host CPUs: $host; IRQs moved: $moved, not movable: $fixed"
for unit in system.slice user.slice init.scope; do echo "$unit: $(cat /sys/fs/cgroup/$unit/cpuset.cpus.effective)"; done
if [ "$host" != "$ALL" ]; then echo 'Lab RAM protection/cap: 9 GiB; lab swap: disabled (not a preallocated RAM pool)'; fi
