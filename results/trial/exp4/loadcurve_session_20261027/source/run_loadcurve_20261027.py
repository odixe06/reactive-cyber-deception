"""Frozen cache, fixed offered loads, generator comparison and real Snort statistics."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

from rcd.netexp import run_exp1 as R
from rcd.netexp.resource_scopes import ScopeMonitor
from rcd.netexp.snort_stats import daq_stats

BASE = R.ROOT/'results/trial/exp4'
SESSION = BASE/'loadcurve_session_20261027'
OVERLAY = SESSION/'compose.stats.yaml'


class Processes(threading.Thread):
    def __init__(self, run, scope):
        super().__init__(daemon=True)
        self.run_dir, self.scope = run, scope
        self.stop_event = threading.Event()

    def run(self):
        ticks = os.sysconf('SC_CLK_TCK')
        with (self.run_dir/'process_samples.csv').open('w', newline='') as fh:
            writer = csv.writer(fh)
            writer.writerow(['t', 'role', 'pid', 'start_ticks', 'name', 'user_s', 'system_s'])
            while not self.stop_event.is_set():
                for role, path in self.scope.paths.items():
                    try: pids = (path/'cgroup.procs').read_text().split()
                    except OSError: continue
                    for pid in pids:
                        try:
                            raw = Path(f'/proc/{pid}/stat').read_text()
                            end = raw.rindex(')'); fields = raw[end+2:].split()
                            writer.writerow([time.time(), role, pid, fields[19], raw[raw.index('(')+1:end],
                                int(fields[11])/ticks, int(fields[12])/ticks])
                        except OSError: continue
                fh.flush(); self.stop_event.wait(.5)


def prepare():
    SESSION.mkdir(parents=True, exist_ok=True)
    OVERLAY.write_text('services:\n  ids:\n    environment:\n      IDS_VERBOSE_STATS: "1"\n'
        '    volumes:\n      - ./ids/run.sh:/usr/local/bin/ids-run:ro\n')
    original = (R.ROOT/'controller/config/exp1_icmp_cache.yaml').read_text()
    control = R.ROOT/'controller/config/exp1_icmp_cache_ctrl.yaml'
    expected = original+'\n# Matched placebo: alert logged, backend stays victim.\nreact: false\n'
    if control.exists():
        assert control.read_text()==expected, 'Existing placebo config differs; preserve and inspect it'
    else:
        control.write_text(expected)


def preflight():
    prepare()
    raw = SESSION/'raw/preflight'; raw.mkdir(parents=True, exist_ok=True)
    subprocess.run(['docker', 'compose', 'up', '-d', '--no-build', 'lab'], check=True)
    subprocess.run(['docker', 'exec', 'rcd-lab', 'python3', '/work/lab/icmp_paced_probe.py',
        '/work/'+str(raw.relative_to(R.ROOT))], check=True, timeout=30)
    subprocess.run(['docker', 'exec', 'rcd-lab', 'chown', '-R', '1000:1000',
        '/work/'+str(raw.relative_to(R.ROOT))], check=True)
    import dpkt
    packets = []
    with (raw/'loopback.pcap').open('rb') as fh:
        for ts, buf in dpkt.pcap.Reader(fh):
            eth = dpkt.ethernet.Ethernet(buf)
            ip = eth.data
            if isinstance(ip, dpkt.ip.IP) and isinstance(ip.data, dpkt.icmp.ICMP) and ip.data.type==8:
                packets.append(ip)
    assert len(packets)>180 and all(ip.len==84 and dpkt.in_cksum(bytes(ip.data))==0 for ip in packets)
    cmd = ['docker', 'run', '--rm', '--network', 'none', '--entrypoint', 'snort',
        '-v', str(raw/'loopback.pcap')+':/probe.pcap:ro', 'rcd/ids:dev', '-r', '/probe.pcap',
        '-c', '/etc/rcd/snort.conf', '-A', 'none', '-k', 'none']
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    (SESSION/'offline_snort.log').write_text(result.stdout+result.stderr)
    assert result.returncode==0 and 'Packet I/O Totals' in result.stdout+result.stderr
    parsed = daq_stats(result.stdout+result.stderr)
    assert parsed['known'], parsed
    (SESSION/'preflight.json').write_text(json.dumps({'loopback_echo_requests': len(packets),
        'ip_length84_all': True, 'icmp_checksum_all': True, 'offline_stats_available': True,
        'offline_daq': parsed,
        'note': 'Offline stats/loopback prove instrumentation and wire shape only; live DAQ drop still unknown.'}, indent=2)+'\n')
    print('loopback wire format and offline Snort stats: PASS', flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stage', choices=['preflight', 'run'], required=True)
    args = ap.parse_args()
    if args.stage=='preflight':
        preflight(); return
    assert (SESSION/'preflight.json').exists(), 'Run preflight first'
    for method, rates in [('normal', [0]), ('hping', [1000, 2000]), ('deadline', [1000, 2000])]:
        for rate in rates:
            for phase in ['redirect', 'placebo']:
                for rep in range(1, 4):
                    path = BASE/f'loadcurve_{method}_20261027'/f'pps{rate}'/phase/f'one_{"sat" if rate else "nosat"}_r{rep}'
                    assert not path.exists(), f'Preserve existing evidence; inspect before rerun: {path}'
    prepare()
    paths = [Path(__file__), R.ROOT/'lab/exp1.py', R.ROOT/'rcd/netexp/icmp_paced.py',
        R.ROOT/'ids/run.sh', R.ROOT/'controller/config/exp1_icmp_cache.yaml',
        R.ROOT/'controller/config/exp1_icmp_cache_ctrl.yaml', OVERLAY, R.ROOT/'compose.yaml',
        R.ROOT/'rcd/netexp/run_exp1.py']
    hashes = {str(p.relative_to(R.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    snapshot = SESSION/'source'; snapshot.mkdir(exist_ok=True)
    for p in paths: shutil.copyfile(p, snapshot/p.name)
    images = subprocess.check_output(['docker', 'image', 'inspect', 'rcd/lab:dev', 'rcd/controller:dev',
        'rcd/ids:dev', '--format', '{{.Id}}'], text=True).splitlines()
    (SESSION/'source_manifest.json').write_text(json.dumps({'sha256': hashes, 'images': images}, indent=2))
    os.environ['COMPOSE_FILE'] = str(R.ROOT/'compose.yaml')+':'+str(OVERLAY)
    monitors = {}; original_start = R.start_stack; original_sh = R.sh

    def start(run, env):
        ok = original_start(run, env)
        if ok:
            scope = ScopeMonitor(run); processes = Processes(run, scope)
            info = json.loads((run/'resource_scopes.json').read_text())['roles']
            assert info['controller']['limits']['cpu.max']=='3000 10000', info['controller']
            assert int(info['controller']['limits']['memory.max'])==4*2**30, info['controller']
            for role in ['lab', 'ids']:
                assert info[role]['limits']['cpu.max'].startswith('max '), info[role]
                assert info[role]['limits']['memory.max']=='max', info[role]
            scope.start(); processes.start(); monitors[str(run)] = (scope, processes)
        return ok

    def sh(cmd, env=None, **kw):
        if 'python3 /work/lab/exp1.py' in cmd:
            cmd += ' --sat-payload 56'
        if cmd == 'docker compose stop controller ids':
            subprocess.run(['docker', 'exec', 'rcd-ids', 'kill', '-USR1', '1'],
                capture_output=True, timeout=10)
            time.sleep(.2)  # traffic is over; collect final counters after graceful stop too
        result = original_sh(cmd, env, **kw)
        if cmd == 'docker compose stop controller ids':
            logs = subprocess.run(['docker', 'logs', 'rcd-ids'], capture_output=True, text=True, timeout=10)
            (R.ROOT/env['RUN_DIR']/'ids_stats.log').write_text(logs.stdout+logs.stderr)
        return result

    R.start_stack = start; R.sh = sh
    try:
        for rep in range(1, 4):
            conditions = [('normal', 0), ('hping', 1000), ('deadline', 1000),
                          ('hping', 2000), ('deadline', 2000)]
            if rep==2: conditions.reverse()
            for method, rate in conditions:
                root = BASE/f'loadcurve_{method}_20261027'
                phases = ['redirect', 'placebo'] if rep!=2 else ['placebo', 'redirect']
                for phase in phases:
                    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==hashes[str(p.relative_to(R.ROOT))] for p in paths)
                    env = {'CONTROLLER_CPU_PERIOD': '10000', 'CONTROLLER_CPU_QUOTA': '3000', 'CONTROLLER_MEM': '4g',
                        'RCD_CONFIG': 'exp1_icmp_cache_ctrl.yaml' if phase=='placebo' else 'exp1_icmp_cache.yaml'}
                    print(time.strftime('%Y-%m-%d %H:%M:%S'), method, rate, phase, rep, flush=True)
                    run = R.run_one('one', 'sat' if rate else 'nosat', rep, 120, 10,
                        10/rate if rate else .01, root/f'pps{rate}'/phase, extra_env=env,
                        sat_mode='paced' if method=='deadline' else 'flood')
                    for monitor in monitors.pop(str(run), ()):
                        monitor.stop_event.set(); monitor.join()
                    assert (run/'meta.json').exists(), run
                    if method=='deadline':
                        stats = [json.loads(p.read_text()) for p in run.glob('sat*_paced.json')]
                        assert len(stats)==10 and all(s['sent']>0 and s['ip_bytes']==84 for s in stats), run
    finally:
        for pair in monitors.values():
            for monitor in pair: monitor.stop_event.set(); monitor.join()
        R.start_stack = original_start; R.sh = original_sh
        subprocess.run(['docker', 'compose', 'stop', 'lab', 'controller', 'ids'], check=True)


if __name__ == '__main__':
    main()
