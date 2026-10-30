"""P3 harness (2026-10-30): management-plane isolation of decoys, disposable user+net namespaces.

Re-executes itself under `unshare -Urnm` (no host network change). Topology mirrors rcd-lab:
bridge mgmt0 10.99.0.254 with the manager API stub on :8081 and honeydata stub on :8000, victim
guest 10.99.0.1 (:22, :11111), clone guest 10.99.0.20 (:22, :11111), an "external" namespace
198.51.100.2:80 routed through the host. Arm B applies the exact iptables/ip6tables rules and bridge-port
command of lab/clone_manager.py (RCD_MGMT_POLICY). Not a KVM test: guest kernels, IPv6 SLAAC,
DHCP and the OVS data plane are checked in the KVM pilot.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/trial/pipeline/p3_mgmt_isolation_20261030'
LISTEN = ("import socket,sys,threading\n"
          "def srv(port, fam=socket.AF_INET, host=''):\n"
          "    s=socket.socket(fam); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)\n"
          "    if fam==socket.AF_INET6: s.setsockopt(socket.IPPROTO_IPV6,socket.IPV6_V6ONLY,1)\n"
          "    s.bind((host,port)); s.listen()\n"
          "    while True:\n"
          "        c,_=s.accept(); c.sendall(b'CANARY-%d' % port); c.close()\n"
          "ports=[int(p) for p in sys.argv[1:]]\n"
          "[threading.Thread(target=srv,args=(p,),daemon=True).start() for p in ports]\n"
          "threading.Thread(target=srv,args=(ports[0],socket.AF_INET6,'::'),daemon=True).start()\n"
          "threading.Event().wait()\n")
PROBE = ("import socket,sys\n"
         "fam=socket.AF_INET6 if ':' in sys.argv[1] else socket.AF_INET\n"
         "try:\n"
         "    s=socket.create_connection((sys.argv[1],int(sys.argv[2])),timeout=1); d=s.recv(64); print(len(d))\n"
         "except OSError: print(-1)\n")


def script(code):
    fd, path = tempfile.mkstemp(suffix='.py')
    os.write(fd, code.encode())
    os.close(fd)
    return path


def sh(cmd, check=True):
    return subprocess.run(cmd, shell=True, check=check, capture_output=True, text=True)


def ns(name, cmd, check=True):
    return sh(f'ip netns exec {name} sh -c {json.dumps(cmd)}', check)


def topology():
    sh('mount -t tmpfs none /run && mkdir -p /run/netns && ip link set lo up')
    sh('ip link add mgmt0 type bridge && ip addr add 10.99.0.254/24 dev mgmt0 && ip link set mgmt0 up')
    for g, ip, tap in [('victim', '10.99.0.1', 'vm1m'), ('clone', '10.99.0.20', 'vm20m')]:
        sh(f'ip netns add {g} && ip link add {tap} type veth peer name eth1 netns {g}')
        ns(g, f'ip link set lo up && ip addr add {ip}/24 dev eth1 && ip link set eth1 up && '
              f'ip route add default via 10.99.0.254')
    sh('ip netns add ext && ip link add up0 type veth peer name eth0 netns ext && '
       'ip addr add 198.51.100.1/24 dev up0 && ip link set up0 up')
    ns('ext', 'ip link set lo up && ip addr add 198.51.100.2/24 dev eth0 && ip link set eth0 up && '
              'ip route add default via 198.51.100.1')
    sh('sysctl -qw net.ipv4.ip_forward=1')
    listen = script(LISTEN)
    quiet = {'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}
    procs = [subprocess.Popen([sys.executable, listen, '8081', '8000', '53'], **quiet)]
    for g in ['victim', 'clone']:
        procs.append(subprocess.Popen(['ip', 'netns', 'exec', g, sys.executable, listen, '22', '11111'], **quiet))
    procs.append(subprocess.Popen(['ip', 'netns', 'exec', 'ext', sys.executable, listen, '80'], **quiet))
    time.sleep(0.5)
    return procs


def attach(tap, policy):
    sys.path.insert(0, str(ROOT / 'lab'))
    import clone_manager as cm
    cm.MGMT_POLICY = policy
    sh(cm.mgmt_port_cmd(tap))
    return cm


def probe(src, dst, port):
    t, path = time.time(), script(PROBE)
    if src == 'host':
        r = sh(f'{sys.executable} {path} {dst} {port}')
    else:
        r = ns(src, f'{sys.executable} {path} {dst} {port}')
    return int(r.stdout.strip()), time.time() - t


def link_local(dev, netns=None):
    cmd = f'ip -6 -o addr show dev {dev} scope link'
    out = (ns(netns, cmd) if netns else sh(cmd)).stdout.split()
    addr = out[out.index('inet6') + 1].split('/')[0] if 'inet6' in out else None
    return f'{addr}%{dev}' if addr else None


def inner(arm):
    procs = topology()
    try:
        run_probes(arm)
    finally:
        for p in procs:
            p.kill()


def run_probes(arm):
    policy = arm == 'B_policy'
    cm = None
    for tap in ['vm1m', 'vm20m']:
        cm = attach(tap, policy)
    if policy:
        cm.sh = sh
        cm.ensure_mgmt_bridge()
    time.sleep(2.5)  # IPv6 DAD for link-local addresses
    host6 = link_local('mgmt0')
    victim6 = link_local('eth1', 'victim')
    attacks = [('clone->manager_api', '10.99.0.254', 8081), ('clone->honeydata_api', '10.99.0.254', 8000),
               ('clone->host_tcp53', '10.99.0.254', 53), ('clone->victim_ssh', '10.99.0.1', 22),
               ('clone->victim_service', '10.99.0.1', 11111), ('clone->external', '198.51.100.2', 80)]
    if host6:
        attacks.append(('clone->manager_api_v6ll', host6.replace('mgmt0', 'eth1'), 8081))
    if victim6:
        attacks.append(('clone->victim_ssh_v6ll', victim6, 22))
    rows = []
    for label, dst, port in attacks:
        n, dt = probe('clone', dst, port)
        rows.append({'arm': arm, 'probe': label, 'kind': 'unauthorized', 'bytes': max(n, 0), 'connected': n >= 0,
                     'seconds': round(dt, 4)})
    for label, dst, port in [('host->clone_ssh', '10.99.0.20', 22), ('host->clone_service', '10.99.0.20', 11111),
                             ('host->victim_ssh', '10.99.0.1', 22)]:
        n, dt = probe('host', dst, port)
        rows.append({'arm': arm, 'probe': label, 'kind': 'legitimate_readiness', 'bytes': max(n, 0),
                     'connected': n >= 0, 'seconds': round(dt, 4)})
    spoof_py = script("import socket;s=socket.socket();s.bind(('10.99.0.1',0));s.settimeout(1);"
                      "print(s.connect_ex(('10.99.0.254',8081)))")
    spoof = ns('clone', f'ip addr add 10.99.0.1/32 dev eth1 && {sys.executable} {spoof_py}', check=False)
    rows.append({'arm': arm, 'probe': 'clone->manager_api_spoofed_src', 'kind': 'unauthorized',
                 'connected': spoof.stdout.strip() == '0', 'bytes': None, 'seconds': None})
    counters = sh('iptables -L -v -n; ip6tables -L -v -n', check=False).stdout if policy else ''
    print(json.dumps({'rows': rows, 'fw_counters': counters, 'ipv6_link_local': [host6, victim6]}))


def main():
    if len(sys.argv) > 1:
        return inner(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    runs = []
    for rep in range(3):
        for arm in (['A_current', 'B_policy'] if rep % 2 == 0 else ['B_policy', 'A_current']):
            r = subprocess.run(['unshare', '-Urnm', sys.executable, __file__, arm], capture_output=True, text=True,
                               env={**os.environ, 'PYTHONPATH': str(ROOT)})
            if r.returncode:
                print(r.stderr[-2000:])
                raise SystemExit(r.returncode)
            res = json.loads(r.stdout.strip().splitlines()[-1])
            runs.append({'rep': rep + 1, 'arm': arm, **res})
            print(rep + 1, arm, {x['probe']: x['connected'] for x in res['rows']}, flush=True)
    (OUT / 'harness_runs.json').write_text(json.dumps(runs, indent=1) + '\n')


if __name__ == '__main__':
    main()
