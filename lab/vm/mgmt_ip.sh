#!/bin/sh
# Management NIC (not on the OVS data plane): MAC 52:54:00:99:00:XX -> 10.99.0.XX/24 (hex byte).
for dev in /sys/class/net/*; do
    mac=$(cat "$dev/address")
    case "$mac" in
        52:54:00:99:00:*)
            n=$(printf '%d' "0x${mac##*:}")
            ip link set "$(basename "$dev")" up
            ip addr add "10.99.0.$n/24" dev "$(basename "$dev")"
            ;;
    esac
done
