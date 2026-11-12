#!/bin/bash
# Reserve CPU2-7 and 9 GiB for measured containers until reboot. Run with the stack stopped: sudo bash scripts/lock_cpus.sh
# Undo: sudo bash scripts/lock_cpus.sh unlock (or reboot). Containers join through experiments/compose.locked.yaml.
set -eu
HOST=0-1,8-15; HOST_MASK=ff03; ALL=0-15; ALL_MASK=ffff
if [ "${1:-lock}" = unlock ]; then
  host=$ALL; mask=$ALL_MASK
  rm -f /run/systemd/system/rcd.slice
else
  host=$HOST; mask=$HOST_MASK
  printf '[Slice]\nAllowedCPUs=2-7\nMemoryMin=9G\n' > /run/systemd/system/rcd.slice
fi
systemctl daemon-reload
[ "$host" = "$ALL" ] || systemctl start rcd.slice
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
