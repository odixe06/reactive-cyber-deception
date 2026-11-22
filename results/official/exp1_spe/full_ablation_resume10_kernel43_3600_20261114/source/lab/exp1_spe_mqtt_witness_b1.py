#!/usr/bin/env python3
"""B1 topology with the identical MQTT witness workload."""
import exp1_spe_mqtt_witness as witness
import exp1_tls as direct

direct.workload = witness.witness_workload

if __name__ == '__main__':
    direct.main()
