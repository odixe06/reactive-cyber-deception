#!/usr/bin/env python3
"""A source-IP pilot: independent service trees within unchanged Exp1 container allocation."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import random
import signal
import socket
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(__file__))
import exp1_tls as direct
from exp1 import OFFLOADS, add_ids_port, no_offload, wait_connected
from mininet.link import Link, TCIntf
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import OVSBridge, OVSSwitch, RemoteController

PROTOCOL = json.loads(Path('/work/experiments/exp1_spe/a_isolation_protocol.json').read_text())


def private_paths(attack_port, legit_port, out, phase):
    flows = (f'in_port=3,ip,nw_dst=172.16.0.1,actions=output:{attack_port}\n'
             f'in_port=3,ip,nw_dst=172.16.0.2,actions=output:{legit_port}\n'
             f'in_port={attack_port},actions=output:3\nin_port={legit_port},actions=output:3\n')
    subprocess.run(['ovs-ofctl', '-O', 'OpenFlow13', '--bundle', 'replace-flows', 's2', '-'],
                   input=flows, text=True, check=True)
    (out / f'private_flows_{phase}.txt').write_text(subprocess.check_output(
        ['ovs-ofctl', '-O', 'OpenFlow13', 'dump-flows', 's2'], text=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proto', choices=['ssh'], required=True)
    parser.add_argument('--seconds', type=int, default=60)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out, branch = args.out, os.environ['RCD_A_BRANCH']
    control_offset = os.environ.get('RCD_A_CONTROL_OFFSET')
    if branch not in ('f_a', 'f_noa'):
        raise ValueError('Unknown A branch')
    ctypes.CDLL('libc.so.6', use_errno=True).prctl(36, 1)
    setLogLevel('warning')
    direct.prepare_keys()
    subprocess.run('mn -c >/dev/null 2>&1', shell=True, check=True)
    net = Mininet(controller=None, switch=OVSSwitch, build=False, autoSetMacs=False, cleanup=True)
    net.addController('c0', controller=RemoteController, ip=socket.gethostbyname('controller'), port=6653)
    s1 = net.addSwitch('s1', protocols='OpenFlow13', failMode='secure', dpid='0000000000000001')
    s2 = net.addSwitch('s2', cls=OVSBridge, protocols='OpenFlow13', dpid='0000000000000002')
    front = net.addHost('front', ip='10.0.0.1/24', mac='00:00:00:00:00:01')
    attacker = net.addHost('a1', ip='10.0.0.3/24', mac='00:00:00:00:00:03')
    legit = net.addHost('l1', ip='10.0.0.5/24', mac='00:00:00:00:00:05')
    backends = {}
    for name, ip, mac, port in [('h1', '172.16.0.1', '02:00:00:00:00:01', 1),
                               ('h2', '172.16.0.1', '02:00:00:00:00:01', 2),
                               ('vlegit', '172.16.0.2', '02:00:00:00:00:02', 5),
                               ('hlegit', '172.16.0.2', '02:00:00:00:00:02', 6)]:
        host = net.addHost(name, ip=ip + '/24', mac=mac)
        net.addLink(host, s2, port2=port)
        backends[name] = host
    net.addLink(front, s1, port2=1)
    for host, port in ((attacker, 3), (legit, 5)):
        net.addLink(host, s1, port2=port, cls=Link, cls2=TCIntf, params2={'delay': '150ms', 'bw': None})
    net.addLink(front, s2, port2=3, intfName1='front-private', addr1='02:00:00:00:00:03',
                params1={'ip': '172.16.0.3/24'})
    net.build()
    roots, clients, captures = {}, {}, []
    relay = agent = None
    cut, lock = {}, threading.Lock()
    original_svc = direct.SVC
    try:
        net.start()
        add_ids_port()
        hosts = [front, attacker, legit, *backends.values()]
        for host in hosts:
            for intf in host.intfNames():
                no_offload(host, intf)
        for switch, ports in [('s1', (1, 3, 5)), ('s2', (1, 2, 3, 5, 6))]:
            for port in ports:
                subprocess.run(f'ethtool -K {switch}-eth{port} {OFFLOADS} >/dev/null 2>&1', shell=True)
        front.cmd('ip addr replace 172.16.0.3/24 dev front-private')
        for ip, mac in [('172.16.0.1', '02:00:00:00:00:01'), ('172.16.0.2', '02:00:00:00:00:02')]:
            front.cmd(f'ip neigh replace {ip} lladdr {mac} nud permanent dev front-private')
        for host in backends.values():
            host.cmd(f'ip neigh replace 172.16.0.3 lladdr 02:00:00:00:00:03 nud permanent dev {host.name}-eth0')
        private_paths(1, 5, out, 'before')
        for host, port in ((attacker, 3), (legit, 5)):
            host.cmd(f'tc qdisc replace dev {host.name}-eth0 root tbf rate {direct.RATE["ssh"]} burst 64kb latency 400ms')
            subprocess.run(['tc', 'qdisc', 'replace', 'dev', f's1-eth{port}', 'root', 'handle', '1:',
                            'tbf', 'rate', direct.RATE['ssh'], 'burst', '64kb', 'latency', '400ms'], check=True)
            subprocess.run(['tc', 'qdisc', 'add', 'dev', f's1-eth{port}', 'parent', '1:1', 'handle', '10:',
                            'netem', 'delay', '150ms', 'limit', '1000'], check=True)
        if not wait_connected():
            raise RuntimeError('Switch not connected')
        endpoints = {name: {'netns': os.readlink(f'/proc/{host.pid}/ns/net'), 'host_pid': host.pid}
                     for name, host in backends.items()}
        real_blob, honey_sha = Path(f'{direct.KEYS}/blob.bin'), None
        if os.environ.get('RCD_HONEY_BLOB') == '1':  # D: honey mount namespaces read a same-size honey blob by the same path
            honey_blob = Path('/dev/shm/rcd-a-honey-blob.bin')
            honey_blob.write_bytes(random.Random(20261106).randbytes(real_blob.stat().st_size))
            honey_sha = hashlib.sha256(honey_blob.read_bytes()).hexdigest()
            for name in ('h2', 'hlegit'):
                subprocess.run(['nsenter', '-t', str(backends[name].pid), '-m', 'mount', '--bind', str(honey_blob), str(real_blob)], check=True)
        for role, name, ip in [('attacker', 'h1', '172.16.0.1'), ('legit', 'vlegit', '172.16.0.2')]:
            direct.SVC = f'{original_svc}-a-{role}'
            roots[role] = direct.start_services(backends[name], 'ssh', ip)
        direct.SVC = original_svc
        (out / 'endpoints.json').write_text(json.dumps(endpoints, indent=2))
        (out / 'service_trees_before.json').write_text(json.dumps({role: direct.tree(root) for role, root in roots.items()}))
        relay = front.popen(['python3', '/work/experiments/exp1_spe/a_isolation_relay.py', '--out', str(out / 'relay.jsonl')],
                            stdout=open(out / 'relay.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True)

        def move_backend():
            with lock:
                if cut.get('attempted'):
                    return {**cut['result'], 'already_attempted': True}
                cut['attempted'] = True
                started = time.time()
                transfers = {}
                for role, source, target in [('attacker', 'h1', 'h2')] + ([('legit', 'vlegit', 'hlegit')] if branch == 'f_noa' else []):
                    folder = out / f'transfer_{role}'
                    folder.mkdir()
                    transfers[role] = direct.migrate(backends[source], backends[target], roots[role], str(folder))
                ok = all(value['ok'] for value in transfers.values())
                if ok:
                    private_paths(2, 6 if branch == 'f_noa' else 5, out, 'after')
                    cut['t'] = time.time()
                    (out / 'cut.json').write_text(json.dumps({'t': cut['t'], 'offset': cut['t'] - cut['start']}))
                cut['result'] = {'ok': ok, 'transfers': transfers, 'wall_s': time.time() - started, 'stable_frontend': True}
                return cut['result']

        agent = direct.serve_agent(move_backend, str(out))
        time.sleep(3)
        for host in [attacker, legit, *backends.values()]:
            log = open(out / f'{host.name}_capture.log', 'w')
            captures.append(host.popen(['tcpdump', '-i', f'{host.name}-eth0', '-s', '96', '-U', '-w',
                                        str(out / f'{host.name}.pcap'), 'tcp', 'port', '4433'], stdout=log, stderr=log))
        time.sleep(1)
        cut['start'] = time.time()
        (out / 'workload_start.json').write_text(json.dumps({'t': cut['start']}))

        def launch(role):
            host = attacker if role.startswith('attacker') else legit
            ip = PROTOCOL['identity']['attacker' if role.startswith('attacker') else 'legit']
            command = ['python3', '/work/experiments/exp1_spe/a_isolation_client.py', '--source-ip', ip,
                       '--source-port', str(PROTOCOL['roles'][role]), '--key', f'{direct.KEYS}/client_key',
                       '--file', f'{direct.KEYS}/blob.bin', '--seconds', str(max(1, args.seconds - 2 - (time.time() - cut['start']))),
                       '--out', str(out / f'{role}.csv')]
            if role.endswith('_old'):
                command += ['--release', str(out / 'release.json')]
            log = open(out / f'{role}.log', 'w')
            clients[role] = host.popen(command, stdout=log, stderr=log)

        launch('attacker_old')
        launch('legit_old')
        ready_deadline = time.monotonic() + 15
        while time.monotonic() < ready_deadline:
            if all((out / f'{role}.ready.json').exists() for role in clients):
                (out / 'release.json').write_text(json.dumps({'t': time.time()}))
                break
            if any(child.poll() is not None for child in clients.values()):
                break
            time.sleep(.05)
        gate_deadline = cut['start'] + args.seconds - 25
        while time.time() < gate_deadline:
            if control_offset is not None:
                reached = time.time() >= cut['start'] + float(control_offset)
            else:
                reached = 't' in cut
            if reached:
                (out / 'new_gate.json').write_text(json.dumps({'t': time.time(), 'control_offset': control_offset}))
                launch('attacker_new')
                launch('legit_new')
                break
            time.sleep(.02)
        for child in clients.values():
            child.wait(timeout=args.seconds + 20)
        (out / 'service_trees_after.json').write_text(json.dumps({role: direct.tree(root) for role, root in roots.items()}))
        (out / 'meta.json').write_text(json.dumps({'proto': 'ssh', 'seconds': args.seconds, 'branch': branch,
            't_start': cut['start'], 't_end': time.time(), 'client_exit': {role: child.returncode for role, child in clients.items()},
            'method': 'source_ip_owned_stable_frontend_criu', 'control_offset': control_offset,
            'real_sha256': hashlib.sha256(real_blob.read_bytes()).hexdigest(), 'honey_sha256': honey_sha}, indent=2))
    finally:
        direct.SVC = original_svc
        for child in clients.values():
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=5)
        for capture in captures:
            if capture.poll() is None:
                capture.send_signal(signal.SIGINT)
                capture.wait(timeout=5)
        if relay and relay.poll() is None:
            os.killpg(relay.pid, signal.SIGTERM)
            relay.wait(timeout=5)
        if agent:
            agent.shutdown()
        for role, root in roots.items():
            direct.SVC = f'{original_svc}-a-{role}'
            direct.stop_services(root, str(out), 'ssh')
        direct.SVC = original_svc
        net.stop()
        subprocess.run(['ip', 'link', 'del', 'ids0'], capture_output=True)


if __name__ == '__main__':
    main()
