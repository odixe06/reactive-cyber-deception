"""P1 harness (2026-10-30): clone admission/reservation/idempotency through the real HTTP endpoint.

The FastAPI app of lab/clone_manager.py runs under uvicorn and receives real concurrent HTTP
requests. Only the host side effects are stubbed: `sh` records commands and turns the QEMU
command into a real `sleep` process (pidfile written), readiness opens after BOOT_S. This is
not a VM startup measurement; KVM pilot and full Exp2 are separate steps.
Arms: A = original manager, B = reservation + failed-boot cleanup, C = B + budget + idempotency.
"""
import concurrent.futures as cf
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import httpx
import psutil
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'lab'))
import clone_manager as cm  # noqa: E402

OUT = ROOT / 'results/trial/pipeline/p1_clone_admission_20261030'
ARMS = {'A_original': '', 'B_reserve': 'reserve', 'C_full': 'full'}
BOOT_S = 1.0
PORT = 18081


class Stub:
    """Host side effects of boot(): overlay/ISO files, a sleeping process per QEMU, readiness timer."""

    def __init__(self):
        self.lock = threading.Lock()
        self.spawns, self.ready_at, self.fault, self.live = [], {}, None, set()

    def sh(self, cmd):
        if cmd.startswith('qemu-img create'):
            if self.fault == 'pre_spawn':
                raise subprocess.CalledProcessError(1, cmd)
            Path(cmd.split()[-1]).write_bytes(b'')
        elif cmd.startswith('genisoimage'):
            Path(re.search(r'-o (\S+)', cmd).group(1)).write_bytes(b'')
        elif cmd.startswith('qemu-system'):
            name = Path(re.search(r'-pidfile (\S+)', cmd).group(1)).stem
            p = subprocess.Popen(['sleep', '600'])
            Path(re.search(r'-pidfile (\S+)', cmd).group(1)).write_text(str(p.pid))
            ip = '10.99.0.' + re.search(r'ifname=vm(\d+)d', cmd).group(1)
            with self.lock:
                self.spawns.append({'name': name, 'pid': p.pid, 't': time.time()})
                self.live.add(p.pid)
                self.ready_at[ip] = time.time() + BOOT_S
        elif cmd.startswith('ethtool') and self.fault == 'post_spawn':
            raise subprocess.CalledProcessError(1, cmd)
        return ''

    def tcp_open(self, ip, port):
        return time.time() >= self.ready_at.get(ip, float('inf'))

    def alive(self):
        with self.lock:
            live = list(self.live)
        out = []
        for pid in live:
            try:
                if psutil.Process(pid).status() != 'zombie':
                    out.append(pid)
            except psutil.NoSuchProcess:
                pass
        return out


def reset(stub):
    for name in list(cm.instances):
        cm.instances.pop(name)
    cm.reserved.clear()
    cm.ops.clear()
    for pid in stub.alive():
        psutil.Process(pid).kill()
    for f in cm.RUNTIME.glob('*'):
        subprocess.run(['rm', '-rf', str(f)])
    stub.spawns.clear()
    stub.ready_at.clear()
    stub.fault = None


def post(client, body):
    t = time.time()
    r = client.post(f'http://127.0.0.1:{PORT}/clone', json=body, timeout=60)
    try:
        payload = r.json()
    except ValueError:  # unhandled server exception: plain-text 500
        payload = {'detail': r.text[:200]}
    return {'status': r.status_code, 'port': payload.get('port') if r.status_code == 200 else None,
            'detail': None if r.status_code == 200 else payload.get('detail'), 'latency_s': time.time() - t}


def burst(bodies):
    barrier = threading.Barrier(len(bodies))
    with httpx.Client() as client, cf.ThreadPoolExecutor(len(bodies)) as ex:
        def go(b):
            barrier.wait()
            return post(client, b)
        return list(ex.map(go, bodies))


def peak_live(stub, horizon):
    """Max QEMU stubs alive at once, sampled while a scenario runs."""
    peak, end = 0, time.time() + horizon
    while time.time() < end:
        peak = max(peak, len(stub.alive()))
        time.sleep(0.01)
    return peak


def scenario(stub, kind, k):
    reset(stub)
    sampler = cf.ThreadPoolExecutor(1).submit(peak_live, stub, BOOT_S + 1.5)
    if kind == 'same_op':
        res = burst([{'op_id': 'flow-1:C', 'pillar': 'C'}] * k)
    elif kind == 'distinct_budget2':
        res = burst([{'op_id': f'flow-{i}:C', 'pillar': 'C'} for i in range(k)])
    elif kind == 'same_op_other_body':
        res = burst([{'op_id': 'flow-1:C', 'pillar': 'C'}, {'op_id': 'flow-1:C', 'pillar': 'I', 'asset': 'victim1'}])
    elif kind.startswith('fault_'):
        stub.fault = kind[6:]
        with httpx.Client() as client:
            res = [post(client, {'op_id': 'flow-f:C', 'pillar': 'C'})]
            stub.fault = None
            time.sleep(0.2)
            orphans_before_retry = len([p for p in stub.alive() if p not in {i['pid'] for i in cm.instances.values()}])
            res.append(post(client, {'op_id': 'flow-f:C', 'pillar': 'C'}))
    elif kind == 'benign_in_storm':
        bodies = [{'op_id': 'storm:C', 'pillar': 'C'}] * k + [{'op_id': 'benign-a:C'}, {'op_id': 'benign-b:C'}]
        res = burst(bodies)
    peak = sampler.result()
    ok = [r for r in res if r['status'] == 200]
    ports = [r['port'] for r in ok]
    by_name = {}
    for s in stub.spawns:
        by_name[s['name']] = by_name.get(s['name'], 0) + 1
    tracked = {i['pid'] for i in cm.instances.values()}
    row = {'kind': kind, 'k': k, 'requests': len(res), 'ok': len(ok),
           'status_counts': {str(s): sum(r['status'] == s for r in res) for s in sorted({r['status'] for r in res})},
           'qemu_spawns': len(stub.spawns), 'max_spawns_same_name': max(by_name.values(), default=0),
           'distinct_ok_ports': len(set(ports)), 'ok_responses_sharing_port': len(ports) - len(set(ports)),
           'peak_live_qemu': peak, 'untracked_live_qemu_after': len([p for p in stub.alive() if p not in tracked]),
           'leftover_files': sorted(f.name for f in cm.RUNTIME.glob('clone*') if not any(
               f.name.startswith(n) for n in cm.instances)),
           'reserved_after': len(cm.reserved),
           'latency_p50_s': sorted(r['latency_s'] for r in res)[len(res) // 2],
           'latency_max_s': max(r['latency_s'] for r in res), 'details': [r['detail'] for r in res if r['detail']][:3]}
    if kind.startswith('fault_'):
        row['orphans_before_retry'] = orphans_before_retry
        row['retry_status'] = res[-1]['status']
    if kind == 'benign_in_storm':
        row['benign_ok'] = sum(r['status'] == 200 for r in res[-2:])
    return row


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stub = Stub()
    cm.RUNTIME = Path(tempfile.mkdtemp(prefix='rcd-p1-'))
    cm.sh, cm.tcp_open, cm.ensure_mgmt_bridge = stub.sh, stub.tcp_open, lambda: None
    cm.fetch_honeydata = lambda asset: ({}, {})
    server = uvicorn.Server(uvicorn.Config(cm.app, host='127.0.0.1', port=PORT, log_level='warning'))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    plan = [('same_op', 2), ('same_op', 8), ('same_op', 32), ('distinct_budget2', 8),
            ('same_op_other_body', 2), ('fault_pre_spawn', 1), ('fault_post_spawn', 1), ('benign_in_storm', 16)]
    rows = []
    for rep in range(3):
        order = list(ARMS.items())
        order = order[rep:] + order[:rep]  # rotate arm order per repetition
        for arm, mode in order:
            cm.ADMISSION, cm.BUDGET = mode, 2 if mode == 'full' else len(cm.CLONE_PORTS)
            for kind, k in plan:
                row = {'rep': rep + 1, 'arm': arm, **scenario(stub, kind, k)}
                rows.append(row)
                print(json.dumps({x: row[x] for x in ['rep', 'arm', 'kind', 'k', 'ok', 'qemu_spawns',
                                                      'max_spawns_same_name', 'peak_live_qemu',
                                                      'untracked_live_qemu_after']}), flush=True)
    reset(stub)
    server.should_exit = True
    (OUT / 'harness_rows.json').write_text(json.dumps(rows, indent=1) + '\n')


if __name__ == '__main__':
    main()
