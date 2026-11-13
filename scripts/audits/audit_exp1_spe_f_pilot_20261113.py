"""Offline review of the completed F pilot; never rewrites frozen output."""
import json
import math
from pathlib import Path
import subprocess
import time

import numpy as np
import pandas as pd

from experiments.exp1_spe.baseline_campaign import digest, ROOT
from experiments.exp1_spe.ks import first_ipi, ks_pair
from experiments.exp1_spe.pilot_f_campaign import candidate_checks, command_for, make_plan
from experiments.exp1_spe.wire import ack_delays, ack_profile, modal_segments, retransmits
from rcd.netexp.analyze_exp1_tls import BULK_FROM_CLIENT, SERVER_PORT, read_flow, rtt_samples

OUT = ROOT / 'results/trial/exp1_spe/f_pilot_kernel43_3600_20261113'
checks = 0


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        raise AssertionError(message)


def compare(actual, expected, path):
    if isinstance(expected, dict):
        check(actual.keys() == expected.keys(), path)
        for key in expected:
            compare(actual[key], expected[key], path + '/' + key)
    elif isinstance(expected, (float, np.floating)):
        check(math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-8), path)
    else:
        check(actual == expected, path)


def load(path):
    return json.loads(path.read_text())


def primary(df, proto, offset, seconds):
    lo = df.t.min() + offset
    bulk = df[(df.c2s == BULK_FROM_CLIENT[proto]) & (df.t >= lo) & (df.t <= lo + seconds)]
    rtt = rtt_samples(df)
    data = bulk[bulk.len > 0]
    duplicate = data.seq.duplicated().sum()
    return {'rtt': rtt[(rtt.t >= lo) & (rtt.t <= lo + seconds)].rtt_ms.median(),
            'th': bulk.len.sum() * 8 / seconds / 1e6,
            'legacy': 100 * duplicate / len(data)}


def main():
    manifest = load(OUT / 'manifest.json')
    check(manifest['plan'] == [list(task) for task in make_plan()], 'frozen plan')
    for name, sha in manifest['source_hashes'].items():
        check(digest(OUT / 'source' / name) == sha, 'snapshot: ' + name)
        check(digest(ROOT / name) == sha, 'current source: ' + name)
    raw_hashes = load(OUT / 'artifact_hashes.json')
    for name, sha in raw_hashes.items():
        check(digest(OUT / name) == sha, 'artifact: ' + name)
    profile = manifest['resource_profile']
    policy = load(OUT / 'source/experiments/exp1/host_policy.json')
    for phase in ('campaign_start', 'measurement_end', 'campaign_end'):
        check(load(OUT / f'host_policy_{phase}.json') == policy, phase)
    expected_allocation = {name: {'cpuset': cpus, 'memory': memory, 'memory_swap': memory,
                           'image': manifest['images'][name]}
        for name, cpus, memory in (('/rcd-controller', '2', 2 * 2**30),
                                  ('/rcd-lab', '4-7', 6 * 2**30), ('/rcd-ids', '4-7', 2**30))}
    for rep, proto, branch, arm in make_plan():
        run = OUT / branch / arm / f'{proto}_r{rep}'
        admission = OUT / f'admission_{branch}_{arm}_{proto}_r{rep}'
        meta = load(run / 'meta.json')
        check(meta['proto'] == proto and meta['seconds'] == 60 and meta['h2_streams'] == 16
              and meta['duplex_rate'], str(run))
        if branch == 'f':
            check(meta['mqtt_criu_compat'] and not meta['fq_pacing'], 'F runtime flags')
        check(load(run / 'cpu_lock.json') == profile == load(admission / 'cpu_lock.json'), 'CPU/RAM/IRQ')
        for phase in ('before_workload', 'after_workload'):
            check(load(admission / f'host_policy_{phase}.json') == policy, 'per-run policy')
        check(not (admission / 'environment_invalid.json').exists(), 'operational rejection')
        check(load(admission / 'runtime_wait.json')['status'] == 'ready', 'admission')
        invocation = load(admission / 'invocation.json')
        check(invocation['exit_code'] == 0 and invocation['argv'] == command_for(OUT, rep, proto, branch, arm), 'invocation')
        for name in ('allocation.json', 'allocation_before_workload.json'):
            check(load(run / name) == expected_allocation, 'allocation')
        startup = load(run / 'startup.json')
        check(all(x['running'] for x in startup.values()), 'startup')
        check(startup['/rcd-controller']['command'] == ['ryu-manager', '--default-log-level', '30',
              '--ofp-tcp-listen-port', '6653', 'rcd_controller.app'], 'CLI')
        check(f'{proto}_r{rep}: exit=0' in (admission / 'runner.log').read_text(), 'runner exit')
    print(f'HASH_AND_RAW_GUARDS_PASS checks={checks}', flush=True)
    rows, wire, ks = load(OUT / 'metrics.json'), load(OUT / 'wire.json'), load(OUT / 'ks.json')
    check(len(rows) == 12, '12 redirect outcomes')
    for row in rows:
        proto, branch, rep = row['proto'], row['branch'], row['rep']
        red, ctrl = (OUT / branch / arm / f'{proto}_r{rep}' for arm in ('redirect', 'control'))
        r, c = (read_flow(p / 'a1.pcap', SERVER_PORT[proto]) for p in (red, ctrl))
        events = pd.read_csv(red / 'controller/events.csv')
        done = float(events.loc[events.event == 'handover_done', 't'].iloc[0])
        offset = done - r.t.min()
        seconds = min(20, 60 - 3 - offset)
        a, b = primary(r, proto, offset, seconds), primary(c, proto, offset, seconds)
        replay = {'rtt_pre_ms': b['rtt'], 'rtt_post_ms': a['rtt'], 'd_rtt_ms': a['rtt'] - b['rtt'],
                  'th_pre_mbps': b['th'], 'th_post_mbps': a['th'],
                  'd_th_pct': 100 * (a['th'] - b['th']) / b['th'], 'retrans_pct': a['legacy']}
        for name, value in replay.items():
            compare(row[name], value, f'{branch}/{proto}_r{rep}/{name}')
        transfer = load(red / 'migrate.json')
        check(row['migration_ok'] == transfer['ok'], 'migration outcome')
        check(row['rst_seen_by_attacker'] == int(((r['flags'] & 4) > 0).sum()), 'RST')
        meta = load(red / 'meta.json')
        check(row['session_continues'] == bool(r.t.max() >= meta['t_start'] + 55 and row['rst_seen_by_attacker'] == 0), 'session proxy')
        alert = json.loads(events.loc[events.event == 'alert', 'detail'].iloc[0])
        sent = r[r.c2s & (r.len > 0) & ((r['flags'] & 0x18) == 0x18)]
        check(int(np.flatnonzero(sent.seq.to_numpy() == alert['alert_seq'])[0]) + 1 == row['alert_pkt'] == 100, 'alert wire packet')
        resolution = r.attrs['timestamp_resolution']
        rt, ct = (df[(df.c2s == BULK_FROM_CLIENT[proto]) & (df.len > 0)].t_ticks.to_numpy() for df in (r, c))
        split = round(done * resolution)
        control_split = int(c.t_ticks.min()) + split - int(r.t_ticks.min())
        actual_ks = ks_pair(first_ipi(rt, split), first_ipi(ct, control_split))
        cell = ks[f'{branch}/{proto}']
        check(cell['verdict'] == 'N/A', 'KS N2 descriptive only')
        index = cell['runs'].index(red.name)
        compare(cell['d'][index], actual_ks['d'], 'KS D')
        compare(cell['scipy_p_reference'][index], actual_ks['p'], 'KS reference p')
        replay_wire = {'redirect': modal_segments(r, split), 'control': modal_segments(c, control_split),
                       'retrans_redirect': retransmits(r, BULK_FROM_CLIENT[proto], split / resolution - 0.3),
                       'retrans_control': retransmits(c, BULK_FROM_CLIENT[proto], control_split / resolution - 0.3)}
        if BULK_FROM_CLIENT[proto]:
            for name, run, df, tick in (('redirect', red, r, split), ('control', ctrl, c, control_split)):
                replay_wire['ack_' + name] = ack_profile(df, ack_delays(run / 'a1.pcap', SERVER_PORT[proto], int(df.cport.iloc[0])), tick / resolution)
        compare(wire[f'{branch}/{proto}_r{rep}'], replay_wire, 'wire')
        compare(row['candidate_checks'], candidate_checks(row, replay_wire), 'candidate checks')
        check(row['candidate_pass'] == all(row['candidate_checks'].values()), 'candidate verdict')
        print(f'REPLAY_PASS {branch}/{proto}_r{rep}', flush=True)
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    check(all(not x['State']['Running'] and not x['State']['OOMKilled'] for x in states), 'cleanup/noOOM')
    result = {'status': 'PASS', 'checked_at': time.time(), 'checks': checks,
              'raw_hashes_verified': len(raw_hashes), 'source_hashes_verified': len(manifest['source_hashes']),
              'raw_runs_verified': 24, 'metric_pairs_replayed': 12, 'wire_pairs_replayed': 12,
              'KS_pairs_replayed': 12, 'official_N': 0, 'containers_stopped_no_oom': True,
              'F_candidate_pass': sum(row['candidate_pass'] for row in rows if row['branch'] == 'f'),
              'limitations': ['N2 screening only', 'IDS DAQ/complete mirror coverage not collected',
                              'Application contents/integrity not proven', 'No independent O attribution']}
    (OUT / 'review_audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
