#!/usr/bin/env python3
"""F topology, same namespace overlay as D-H2, persistent SSH file-read client."""
import json
import subprocess

import exp1_spe_content as content


def ssh_workload(attacker, proto, out, seconds):
    if proto != 'ssh':
        raise ValueError('SSH content suite only')
    with open(f'{out}/content_hashes.json', 'w') as fh:
        json.dump({'real': content.sha256(content.REAL_BLOB),
                   'honey': content.sha256(content.HONEY_BLOB) if content.OVERLAY else None,
                   'success_status': 'ok', 'read_mode': 'reopen_per_request'}, fh)
    with open('/tmp/a1_stunnel.conf', 'w') as fh:
        fh.write('pid = /tmp/a1_stunnel.pid\nforeground = no\nclient = yes\n[ssh]\n'
                 'accept = 127.0.0.1:2222\nconnect = 10.0.0.1:4433\n')
    attacker.cmd('stunnel /tmp/a1_stunnel.conf; sleep 1')
    log = open(f'{out}/client.log', 'w')
    return attacker.popen(['python3', '/work/experiments/exp1_spe/ssh_content_client.py',
                          '--key', f'{content.KEYS}/client_key', '--file', content.REAL_BLOB,
                          '--seconds', str(seconds - 2), '--out', f'{out}/content.csv'],
                         stdout=log, stderr=subprocess.STDOUT)


content.proxy.start_services = content.start_with_overlay
content.proxy.workload = ssh_workload

if __name__ == '__main__':
    content.proxy.main()
