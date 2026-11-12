"""Diagnostic-only observer around unchanged B1 workload and migration code.

Record socket/queue state in both backend namespaces; apply no TCP/route changes.
Use the same observer for B1 and its non-redirect control.
"""
import json
from pathlib import Path
import subprocess
import threading
import time

import exp1_tls as baseline

NODES = {}
WORKLOAD = baseline.workload


class DiagnosticNet(baseline.Mininet):
    def addHost(self, name, *args, **kwargs):
        host = super().addHost(name, *args, **kwargs)
        if name in ('h1', 'h2'):
            NODES[name] = host
        return host


def capture(argv):
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=3)
    except subprocess.TimeoutExpired:
        return {'argv': argv, 'exit_code': 124, 'stdout': '', 'stderr': 'observer timeout'}
    return {'argv': argv, 'exit_code': result.returncode,
            'stdout': result.stdout, 'stderr': result.stderr}


def namespace(host, *argv):
    return capture(['nsenter', '-t', str(host.pid), '-n', *argv])


def snapshot(path, phase):
    result = {'t': time.time(), 'phase': phase, 'nodes': {}}
    for name, host in NODES.items():
        result['nodes'][name] = {
            'route': namespace(host, 'ip', '-details', 'route', 'get', '10.0.0.3'),
            'netfilter': namespace(host, 'iptables-save', '-c'),
            'tcp_sysctl': namespace(host, 'sysctl', 'net.ipv4.tcp_mtu_probing',
                                    'net.ipv4.tcp_congestion_control', 'net.ipv4.tcp_base_mss'),
        }
    result['qdisc'] = capture(['tc', '-s', 'qdisc', 'show', 'dev', 's1-eth3'])
    path.write_text(json.dumps(result, indent=2) + '\n')


def observed_workload(attacker, proto, out, seconds):
    out = Path(out)
    snapshot(out / 'tcp_before.json', 'before_workload')
    stop = threading.Event()

    def observe():
        with (out / 'socket_samples.jsonl').open('w') as fh:
            iteration = 0
            while not stop.is_set():
                row = {'t': time.time(), 'monotonic_s': time.monotonic(), 'sockets': {}}
                for name, host in NODES.items():
                    row['sockets'][name] = namespace(host, 'ss', '-tinm', 'sport = :8443')
                if iteration % 10 == 0:
                    row['qdisc'] = capture(['tc', '-s', 'qdisc', 'show', 'dev', 's1-eth3'])
                fh.write(json.dumps(row) + '\n')
                fh.flush()
                iteration += 1
                stop.wait(.1)

    observer = threading.Thread(target=observe, daemon=True)
    observer.start()
    try:
        process = WORKLOAD(attacker, proto, str(out), seconds)
    except BaseException:
        stop.set()
        observer.join(timeout=7)
        raise
    original_wait = process.wait

    def wait(*args, **kwargs):
        try:
            return original_wait(*args, **kwargs)
        finally:
            stop.set()
            observer.join(timeout=7)
            snapshot(out / 'tcp_after.json', 'after_workload')

    process.wait = wait
    return process


if __name__ == '__main__':
    baseline.Mininet = DiagnosticNet
    baseline.workload = observed_workload
    baseline.main()
