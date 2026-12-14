#!/bin/bash
# Trial Pi envelope on top of the locked host: CPU2-5 ceiling 500 MHz, rcd-pi.slice = CPU2-5, 4 GiB, no swap.
# Run with the stack stopped: sudo bash experiments/exp4/pi_host.sh [apply|restore]. Restore returns CPU2-5 to 3.6 GHz.
set -eu
if [ "$EUID" -ne 0 ]; then echo 'Root required' >&2; exit 1; fi
if [ -n "$(docker ps -q --filter name=^rcd-)" ]; then echo 'Stop measured stack first' >&2; exit 1; fi
khz=500000
if [ "${1:-apply}" = restore ]; then
  khz=3600000
  rm -f /run/systemd/system/rcd-pi.slice
else
  printf '[Slice]\nAllowedCPUs=2-5\nMemoryMax=4G\nMemorySwapMax=0\n' > /run/systemd/system/rcd-pi.slice
fi
systemctl daemon-reload
for c in 2 3 4 5; do
  echo "$khz" > /sys/devices/system/cpu/cpu$c/cpufreq/scaling_max_freq
  [ "$(cat /sys/devices/system/cpu/cpu$c/cpufreq/scaling_max_freq)" = "$khz" ]
done
echo "CPU2-5 ceiling: $khz kHz"
