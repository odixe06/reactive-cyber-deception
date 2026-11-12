"""Audit diagnostic raw and summarize socket/queue evidence; no network traffic."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import time

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from experiments.exp1_spe.ks import handover_done, cell_report, run_pair as ks_pair
from experiments.exp1_spe.wire import run_pair as wire_pair
from rcd.netexp.analyze_exp1_tls import analyse, read_flow

OUT = Path(__file__).resolve().parent
checks = []


def read(path):
    return json.loads(path.read_text())


def check(name, ok):
    checks.append({'check': name, 'pass': bool(ok)})
    if not ok:
        raise RuntimeError(name)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as fh:
        for block in iter(lambda: fh.read(2**20), b''):
            h.update(block)
    return h.hexdigest()


def same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def main():
    manifest = read(OUT / 'manifest.json')
    artifacts = read(OUT / 'artifact_hashes.json')
    check('76 artifact SHA', len(artifacts) == 76 and all(sha(OUT / n) == v for n, v in artifacts.items()))
    sources = manifest['source_hashes']
    check('72 frozen source SHA', len(sources) == 72 and all(sha(OUT / 'source' / n) == v for n, v in sources.items()))
    changed = [n for n, v in sources.items() if sha(ROOT / n) != v]
    check('only post-job KS reporting change', changed == ['rcd/netexp/analyze_exp1_tls.py'])
    original = (OUT / 'source' / changed[0]).read_text()
    expected = original.replace(
        '# Table 2 acceptance (§4.2.3): dRTT <= 3 ms, |dTh| <= 2 %, retrans < 0.2 %, every KS p > 0.10, no reset,\n'
        '# and the session goes on after the redirection\n',
        '# Performance/function budgets; KS values remain descriptive (owner 2026-11-12).\n')
    expected = expected.replace(', "ks_all_p_gt_0_10"', '').replace('    df["ks_all_p_gt_0_10"] = df.ks_p_min > 0.10\n', '')
    check('KS reporting diff exact; numerical metrics unchanged', (ROOT / changed[0]).read_text() == expected)
    done = handover_done(OUT / 'redirect/h2_r1')
    redirect_start = read(OUT / 'redirect/h2_r1/meta.json')['t_start']
    profile = manifest['resource_profile']
    policy = read(OUT / 'source/experiments/exp1/host_policy.json')
    allocation = {'/rcd-controller': ('2', 2 * 2**30), '/rcd-lab': ('4-7', 6 * 2**30), '/rcd-ids': ('4-7', 2**30)}
    sockets, queues, windows, raw = [], [], [], []
    for arm in ('control', 'redirect'):
        run, admission = OUT / arm / 'h2_r1', OUT / f'admission_{arm}_h2'
        meta = read(run / 'meta.json')
        check(f'{arm} workload', meta['proto'] == 'h2' and meta['seconds'] == 60 and meta['h2_streams'] == 16 and meta['duplex_rate'] and meta['client_exit'] == 0)
        for name in ('allocation_before_workload.json', 'allocation.json'):
            actual = read(run / name)
            check(f'{arm}/{name}', all((actual[n]['cpuset'], actual[n]['memory']) == v and actual[n]['memory_swap'] == v[1] and actual[n]['image'] == manifest['images'][n] for n, v in allocation.items()))
        startup = read(run / 'startup.json')
        check(f'{arm} startup', all(s['running'] for s in startup.values()) and startup['/rcd-controller']['command'] == ['ryu-manager', '--default-log-level', '30', '--ofp-tcp-listen-port', '6653', 'rcd_controller.app'])
        check(f'{arm} resource profile', all(read(p) == profile for p in (run / 'cpu_lock.json', admission / 'cpu_lock.json')))
        for phase in ('before', 'after'):
            check(f'{arm} policy {phase}', read(admission / f'host_policy_{phase}_workload.json') == policy)
            b = read(admission / f'background_budget_{phase}_workload.json')
            check(f'{arm} budget {phase}', b['cpu_max'] == '200000 100000' and b['cpus'] == '8-15' and 'rbps=16777216 wbps=16777216' in b['io_max'])
        check(f'{arm} admission', read(admission / 'runtime_wait.json')['status'] == 'ready')
        check(f'{arm} no runtime rejection', not (run / 'environment_invalid.json').exists() and not (admission / 'environment_invalid.json').exists())
        check(f'{arm} runner', read(admission / 'invocation.json')['exit_code'] == 0 and 'h2_r1: exit=0' in (admission / 'runner.log').read_text())
        host = pd.read_csv(admission / 'host_samples.csv')
        check(f'{arm} temperature guard', host.cpu_package_temp_millideg.notna().all() and host.cpu_package_temp_millideg.max() <= 98000)
        rows = [json.loads(line) for line in (run / 'socket_samples.jsonl').read_text().splitlines()]
        check(f'{arm} observer coverage', len(rows) == 510 and rows[0]['t'] <= meta['t_start'] + 1 and rows[-1]['t'] >= meta['t_start'] + 55)
        check(f'{arm} observer commands', all(s['exit_code'] == 0 for row in rows for s in row['sockets'].values()))
        anchor = done if arm == 'redirect' else meta['t_start'] + done - redirect_start
        for row in rows:
            for node, result in row['sockets'].items():
                text = result['stdout']
                if 'ESTAB' not in text:
                    continue
                values = {k: float(v) for k, v in re.findall(r'\b(mss|pmtu|advmss|cwnd|bytes_sent|bytes_retrans|bytes_acked|data_segs_out|unacked|reord_seen|lost|sacked):(\d+)', text)}
                match = re.search(r'\brtt:([\d.]+)', text)
                values.update(arm=arm, node=node, relative_s=row['t']-anchor, rtt_ms=float(match[1]))
                values['cwnd_mss_rtt_mbps'] = values['cwnd'] * values['mss'] * 8 / (values['rtt_ms'] / 1000) / 1e6
                sockets.append(values)
            if 'qdisc' in row:
                text = row['qdisc']['stdout']
                backlog = re.search(r'backlog (\S+) (\d+)p', text)
                queues.append({'arm': arm, 'relative_s': row['t']-anchor, 'dropped': int(re.search(r'dropped (\d+)', text)[1]), 'backlog_bytes_text': backlog[1], 'backlog_packets': int(backlog[2])})
        events = pd.read_csv(run / 'controller/events.csv')
        check(f'{arm} handover count', int((events.event == 'handover_done').sum()) == int(arm == 'redirect'))
        snapshots = {phase: read(run / f'tcp_{phase}.json') for phase in ('before', 'after')}
        check(f'{arm} snapshots', all(item['exit_code'] == 0 for snap in snapshots.values() for node in snap['nodes'].values() for item in node.values()))
        if arm == 'redirect':
            check('CRIU success', read(run / 'migrate.json')['ok'] and 'Dumping finished successfully' in (run / 'criu_dump.log').read_text() and 'Restore finished successfully' in (run / 'criu_restore.log').read_text())
        raw.append({'arm': arm, 'observer_rows': len(rows), 'meta': meta, 'snapshots': snapshots})
        flow = read_flow(run / 'a1.pcap', 8443)
        for lo, hi in ((0, 1), (1, 5), (5, 20), (0, 20), (20, 40)):
            data = flow[(~flow.c2s) & (flow.len > 0) & (flow.t >= anchor + lo) & (flow.t < anchor + hi)]
            windows.append({'arm': arm, 'from_s': lo, 'to_s': hi, 'mbps': float(data.len.sum() * 8 / (hi-lo) / 1e6)})
    metrics = [analyse(OUT / 'redirect/h2_r1', OUT / 'control/h2_r1')]
    wire = {'h2': wire_pair(OUT / 'redirect/h2_r1', OUT / 'control/h2_r1', 'h2')}
    ks = {'h2': {**cell_report(OUT / 'redirect', OUT / 'control', 'h2'), 'pair': ks_pair(OUT / 'redirect/h2_r1', OUT / 'control/h2_r1', 'h2')}}
    check('raw metrics recompute', same(metrics, read(OUT / 'metrics.json')))
    check('raw wire recompute', same(wire, read(OUT / 'wire.json')))
    check('raw KS recompute', same(ks, read(OUT / 'ks.json')))
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    check('containers stopped and no OOM', all(not s['State']['Running'] and not s['State']['OOMKilled'] for s in states))
    pd.DataFrame(sockets).to_csv(OUT / 'socket_summary.csv', index=False)
    pd.DataFrame(queues).to_csv(OUT / 'queue_summary.csv', index=False)
    pd.DataFrame(windows).to_csv(OUT / 'throughput_windows.csv', index=False)
    (OUT / 'post_completion_audit.json').write_text(json.dumps({'status': 'PASS', 'checked_at': time.time(), 'checks': checks, 'raw_runs': raw, 'throughput_windows': windows, 'post_job_source_change': changed}, indent=2) + '\n')
    print(json.dumps({'status': 'PASS', 'checks': len(checks), 'socket_samples': len(sockets), 'queue_samples': len(queues), 'windows': windows}))


if __name__ == '__main__':
    main()
