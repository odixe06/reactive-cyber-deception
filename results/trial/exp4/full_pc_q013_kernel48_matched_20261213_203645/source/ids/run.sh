#!/bin/bash
# Detector (Snort) + Post collector (tcpdump PCAP) on the mirror interface.
set -e
IFACE=${IDS_IFACE:-ids0}
RULES=${IDS_RULES:-/etc/rcd/rules/local.rules}
echo "ids: waiting for $IFACE and /tmp/snort_alert"
until ip link show "$IFACE" >/dev/null 2>&1 && [ -S /tmp/snort_alert ]; do sleep 1; done
cp "$RULES" /etc/rcd/rules/active.rules
sed -i "s#local.rules#active.rules#" /etc/rcd/snort.conf
mkdir -p /data/pcap
tcpdump -i "$IFACE" -U -w "/data/pcap/post_collector_$(date +%Y%m%d_%H%M%S).pcap" >/dev/null 2>&1 &
echo "ids: snort on $IFACE with $RULES"
# Opt-in trial instrumentation: startup/final DAQ counters, no per-packet stdout.
QUIET=(-q)
if [ "${IDS_VERBOSE_STATS:-0}" = 1 ]; then QUIET=(); fi
exec snort "${QUIET[@]}" --daq afpacket -i "$IFACE" -A unsock -l /tmp -c /etc/rcd/snort.conf -k none
