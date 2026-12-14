#!/bin/bash
# Trial Pi envelope on top of the locked host: CPU2-5 ceiling 500|600 MHz, rcd-pi.slice = CPU2-5, 4 GiB, no swap;
# user.slice (desktop apps) capped at 50% of one CPU so it cannot push housekeeping load or package heat.
# Run with the stack stopped: sudo bash experiments/exp4/pi_host.sh apply 500|600, or restore (CPU2-5 back to 3.6 GHz).
set -eu
if [ "$EUID" -ne 0 ]; then echo 'Root required' >&2; exit 1; fi
if [ -n "$(docker ps -q --filter name=^rcd-)" ]; then echo 'Stop measured stack first' >&2; exit 1; fi
if [ "${1:-}" = restore ]; then
  khz=3600000
  rm -f /run/systemd/system/rcd-pi.slice
  systemctl set-property --runtime user.slice CPUQuota=
elif [ "${1:-}" = apply ] && { [ "${2:-}" = 500 ] || [ "${2:-}" = 600 ]; }; then
  khz=$(( $2 * 1000 ))
  printf '[Slice]\nAllowedCPUs=2-5\nMemoryMax=4G\nMemorySwapMax=0\n' > /run/systemd/system/rcd-pi.slice
  systemctl set-property --runtime user.slice CPUQuota=50%
else
  echo 'Usage: pi_host.sh apply 500|600 | restore' >&2; exit 1
fi
systemctl daemon-reload
for c in 2 3 4 5; do
  echo "$khz" > /sys/devices/system/cpu/cpu$c/cpufreq/scaling_max_freq
  [ "$(cat /sys/devices/system/cpu/cpu$c/cpufreq/scaling_max_freq)" = "$khz" ]
done
echo "CPU2-5 ceiling: $khz kHz; user.slice cpu.max: $(cat /sys/fs/cgroup/user.slice/cpu.max)"
