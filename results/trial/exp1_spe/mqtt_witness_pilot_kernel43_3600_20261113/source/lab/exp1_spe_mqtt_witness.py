#!/usr/bin/env python3
"""F topology, one MQTT publisher/subscriber connection with delivery ledgers."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
import exp1_tls_proxy as proxy


def witness_workload(attacker, proto, out, seconds):
    if proto != 'mqtt':
        raise ValueError('MQTT witness suite only')
    return attacker.popen(['python3', '/work/experiments/exp1_spe/mqtt_witness_client.py',
                           '--seconds', str(seconds - 2), '--out', out],
                          stdout=open(f'{out}/client.log', 'w'), stderr=subprocess.STDOUT)


proxy.workload = witness_workload

if __name__ == '__main__':
    proxy.main()
