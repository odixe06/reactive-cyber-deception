"""Offline raw/source/ledger and numeric replay of the twelve-run D-H2 pilot."""
import json
from pathlib import Path
import random
import hashlib
import statistics
import subprocess
import time

import pandas as pd

from scripts.audits import audit_exp1_spe_f_pilot_20261113 as audit
from experiments.exp1_spe.content import application_report
from experiments.exp1_spe.ks import first_ipi, ks_pair
from experiments.exp1_spe.pilot_d_h2_campaign import command_for, ledger_checks, make_plan
from experiments.exp1_spe.pilot_f_campaign import candidate_checks
from experiments.exp1_spe.wire import modal_segments, retransmits
from rcd.netexp.analyze_exp1_tls import read_flow

OUT = audit.ROOT / 'results/trial/exp1_spe/d_h2_kernel43_3600_20261113'


def main():
    manifest = audit.load(OUT / 'manifest.json')
    audit.check(manifest['plan'] == [list(task) for task in make_plan()], 'frozen plan')
    for name, sha in manifest['source_hashes'].items():
        audit.check(audit.digest(OUT / 'source' / name) == sha, 'snapshot: ' + name)
        audit.check(audit.digest(audit.ROOT / name) == sha, 'current source: ' + name)
    raw_hashes = audit.load(OUT / 'artifact_hashes.json')
    for name, sha in raw_hashes.items():
        audit.check(audit.digest(OUT / name) == sha, 'raw: ' + name)
    profile = manifest['resource_profile']
    policy = audit.load(OUT / 'source/experiments/exp1/host_policy.json')
    for phase in ('campaign_start', 'measurement_end', 'campaign_end'):
        audit.check(audit.load(OUT / f'host_policy_{phase}.json') == policy, phase)
    allocation = {name: {'cpuset': cpus, 'memory': memory, 'memory_swap': memory,
                        'image': manifest['images'][name]}
        for name, cpus, memory in (('/rcd-controller', '2', 2 * 2**30),
                                  ('/rcd-lab', '4-7', 6 * 2**30), ('/rcd-ids', '4-7', 2**30))}
    apps = audit.load(OUT / 'application.json')
    honey_sha = hashlib.sha256(random.Random(20261106).randbytes(262144)).hexdigest()
    for rep, branch, arm in make_plan():
        run = OUT / branch / arm / f'h2_r{rep}'
        admission = OUT / f'admission_{branch}_{arm}_h2_r{rep}'
        invocation = audit.load(admission / 'invocation.json')
        audit.check(invocation == {'argv': command_for(OUT, rep, branch, arm), 'exit_code': 0}, 'invocation')
        audit.check(audit.load(run / 'cpu_lock.json') == profile == audit.load(admission / 'cpu_lock.json'), 'CPU/IRQ/RAM')
        for phase in ('before_workload', 'after_workload'):
            audit.check(audit.load(admission / f'host_policy_{phase}.json') == policy, 'per-run policy')
        audit.check(not (admission / 'environment_invalid.json').exists(), 'operational rejection')
        audit.check(audit.load(admission / 'runtime_wait.json')['status'] == 'ready', 'admission')
        for name in ('allocation.json', 'allocation_before_workload.json'):
            audit.check(audit.load(run / name) == allocation, 'allocation')
        startup = audit.load(run / 'startup.json')
        audit.check(all(x['running'] for x in startup.values()), 'startup')
        audit.check(startup['/rcd-controller']['command'] == ['ryu-manager', '--default-log-level', '30',
            '--ofp-tcp-listen-port', '6653', 'rcd_controller.app'], 'CLI')
        meta = audit.load(run / 'meta.json')
        audit.check(meta['proto'] == 'h2' and meta['seconds'] == 60 and meta['h2_streams'] == 16
                    and meta['duplex_rate'], 'workload')
        hashes = audit.load(run / 'content_hashes.json')
        audit.check(hashes['honey'] == (honey_sha if branch == 'f_d' else None), 'honey fixture')
        audit.check(hashes['real'] != hashes['honey'], 'distinct real/honey')
        app = application_report(run)
        app['ledger_checks'] = ledger_checks(app)
        audit.compare(apps[f'{branch}/{arm}/h2_r{rep}'], app, 'application replay')
    print(f'HASH_GUARD_LEDGER_PASS checks={audit.checks}', flush=True)
    rows, wires, ks = (audit.load(OUT / name) for name in ('metrics.json', 'wire.json', 'ks.json'))
    audit.check(len(rows) == 6, 'six redirect outcomes')
    for row in rows:
        branch, rep = row['branch'], row['rep']
        red, control = (OUT / branch / arm / f'h2_r{rep}' for arm in ('redirect', 'control'))
        r, c = (read_flow(run / 'a1.pcap', 8443) for run in (red, control))
        events = pd.read_csv(red / 'controller/events.csv')
        done = float(events.loc[events.event == 'handover_done', 't'].iloc[0])
        offset = done - r.t.min()
        seconds = min(20, 57 - offset)
        a, b = audit.primary(r, 'h2', offset, seconds), audit.primary(c, 'h2', offset, seconds)
        replay = {'rtt_pre_ms': b['rtt'], 'rtt_post_ms': a['rtt'], 'd_rtt_ms': a['rtt'] - b['rtt'],
                  'th_pre_mbps': b['th'], 'th_post_mbps': a['th'],
                  'd_th_pct': 100 * (a['th'] - b['th']) / b['th'], 'retrans_pct': a['legacy']}
        for name, value in replay.items():
            audit.compare(row[name], value, f'{branch}/h2_r{rep}/{name}')
        audit.check(row['migration_ok'] == audit.load(red / 'migrate.json')['ok'], 'migration outcome')
        audit.check(row['rst_seen_by_attacker'] == int(((r['flags'] & 4) > 0).sum()), 'RST')
        audit.check(row['session_continues'] == bool(r.t.max() >= audit.load(red / 'meta.json')['t_start'] + 55 and row['rst_seen_by_attacker'] == 0), 'session proxy')
        audit.check(row['alert_pkt'] == 100, 'recorded alert packet')
        alert = json.loads(events.loc[events.event == 'alert', 'detail'].iloc[0])
        sent = r[r.c2s & (r.len > 0) & ((r['flags'] & 0x18) == 0x18)]
        audit.check(int((sent.seq == alert['alert_seq']).to_numpy().nonzero()[0][0]) + 1 == 100, 'wire alert packet')
        resolution = r.attrs['timestamp_resolution']
        split = round(done * resolution)
        control_split = int(c.t_ticks.min()) + split - int(r.t_ticks.min())
        traits = {'redirect': modal_segments(r, split), 'control': modal_segments(c, control_split),
                  'retrans_redirect': retransmits(r, False, split / resolution - 0.3),
                  'retrans_control': retransmits(c, False, control_split / resolution - 0.3)}
        audit.compare(wires[f'{branch}/h2_r{rep}'], traits, 'wire replay')
        score = ks_pair(first_ipi(r[(~r.c2s) & (r.len > 0)].t_ticks.to_numpy(), split),
                        first_ipi(c[(~c.c2s) & (c.len > 0)].t_ticks.to_numpy(), control_split))
        index = ks[branch]['runs'].index(f'h2_r{rep}')
        audit.check(ks[branch]['verdict'] == 'N/A', 'KS descriptive/N2')
        audit.compare(ks[branch]['d'][index], score['d'], 'KS D')
        audit.compare(ks[branch]['scipy_p_reference'][index], score['p'], 'KS reference p')
        audit.compare(row['transport_checks'], candidate_checks(row, traits), 'transport checks')
        audit.compare(row['application_checks'], apps[f'{branch}/redirect/h2_r{rep}']['ledger_checks'], 'ledger checks')
        if branch == 'f_d':
            app = apps[f'f_d/redirect/h2_r{rep}']
            post = app['phases']['after']
            f_times = [x['migrate_s'] for x in rows if x['branch'] == 'f']
            checks = {'real_before_cut': app['phases']['before']['real'] > 0,
                'honey_after_cut': post['honey'] > 0,
                'no_postcut_leak_or_failure': post['real'] == post['other'] == post['failed'] == 0,
                'noD_positive_controls': all(all(apps[f'{b}/redirect/h2_r{i}']['ledger_checks'].values()) and
                    apps[f'{b}/redirect/h2_r{i}']['phases']['after']['real'] > 0 for b in ('b1', 'f') for i in (1, 2)),
                'all_controls_real_and_complete': all(all(value['ledger_checks'].values()) and
                    value['phases']['uncut']['real'] == value['terminal'] for key, value in apps.items() if '/control/' in key),
                'agent_wall_overhead_le_10ms': row['migrate_s'] <= statistics.median(f_times) + .010}
            audit.compare(row['D_checks'], checks, 'D checks')
            audit.check(row['D_candidate_pass'] == (all(checks.values()) and all(row['transport_checks'].values()) and all(row['application_checks'].values())), 'D outcome')
        print(f'REPLAY_PASS {branch}/h2_r{rep}', flush=True)
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    audit.check(all(not x['State']['Running'] and not x['State']['OOMKilled'] for x in states), 'cleanup/noOOM')
    result = {'status': 'PASS', 'checked_at': time.time(), 'checks': audit.checks,
              'raw_hashes_verified': len(raw_hashes), 'source_hashes_verified': len(manifest['source_hashes']),
              'runs_verified': 12, 'application_ledgers_replayed': 12, 'metric_wire_KS_pairs_replayed': 6,
              'D_candidate_pass': sum(row.get('D_candidate_pass', False) for row in rows),
              'attempts': sum(app['attempted'] for app in apps.values()),
              'terminal': sum(app['terminal'] for app in apps.values()),
              'postcut_D': {f'h2_r{i}': apps[f'f_d/redirect/h2_r{i}']['phases']['after'] for i in (1, 2)},
              'official_N': 0, 'containers_stopped_no_oom': True,
              'limits': ['N2/H2-only', 'Random-byte fixture, not credibility/authenticated business state',
                         'IDS full coverage/DAQ not collected', 'SSH/MQTT/A/P not tested here']}
    (OUT / 'review_audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
