#!/bin/bash
# Start the OVS kernel datapath inside the privileged lab container.
set -e
modprobe openvswitch 2>/dev/null || echo "warning: modprobe openvswitch failed (module built in or missing?)"
mkdir -p /var/run/openvswitch
service openvswitch-switch start >/dev/null
ovs-vsctl --timeout=10 show >/dev/null
echo "lab: OVS $(ovs-vswitchd --version | head -1 | awk '{print $NF}') ready"
exec "$@"
