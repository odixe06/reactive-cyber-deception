"""Verify frozen MQTT witness artifacts/guards and independently replay all outcomes."""
import argparse
import json
from pathlib import Path
import subprocess
import time

from experiments.exp1_spe.mqtt_witness_analysis import application, network
from experiments.exp1_spe.mqtt_witness_campaign import command_for, make_plan
from scripts.audits import audit_exp1_spe_f_pilot_20261113 as audit


def main(out, phase):
    out = out.resolve()
    manifest = audit.load(out / 'manifest.json')
    plan = make_plan(phase)
    audit.check(manifest['phase'] == phase and manifest['plan'] == [list(case) for case in plan], 'locked plan')
    for name, sha in manifest['source_hashes'].items():
        audit.check(audit.digest(out / 'source' / name) == sha, 'source snapshot: ' + name)
        audit.check(audit.digest(audit.ROOT / name) == sha, 'current source: ' + name)
    raw = audit.load(out / 'artifact_hashes.json')
    for name, sha in raw.items():
        audit.check(audit.digest(out / name) == sha, 'raw: ' + name)
    completion = audit.load(out / 'completion_audit.json')
    audit.check(completion['phase'] == phase and completion['trial_runs'] == len(plan) and
                completion['official_N'] == 0 and completion['status'] == 'WORKFLOW_COMPLETE_REVIEW_REQUIRED', 'completion')
    policy = audit.load(out / 'source/experiments/exp1/host_policy.json')
    profile = manifest['resource_profile']
    for stage in ('campaign_start', 'measurement_end', 'campaign_end'):
        audit.check(audit.load(out / f'host_policy_{stage}.json') == policy, 'host policy: ' + stage)
    allocation = {name: {'cpuset': cpus, 'memory': memory, 'memory_swap': memory, 'image': manifest['images'][name]}
        for name, cpus, memory in (('/rcd-controller', '2', 2 * 2**30), ('/rcd-lab', '4-7', 6 * 2**30), ('/rcd-ids', '4-7', 2**30))}
    budget = audit.load(out / 'background_budget_campaign_start.json')
    apps = audit.load(out / 'application.json')
    expected_keys = {f'{branch}/{arm}/mqtt_r{rep}' for rep, branch, arm in plan}
    audit.check(set(apps) == expected_keys, 'application inventory')
    for rep, branch, arm in plan:
        key = f'{branch}/{arm}/mqtt_r{rep}'
        run, admission = out / key, out / f'admission_{branch}_{arm}_mqtt_r{rep}'
        audit.check(audit.load(admission / 'invocation.json') == {'argv': command_for(out, rep, branch, arm), 'exit_code': 0}, 'invocation')
        audit.check(audit.load(run / 'cpu_lock.json') == profile == audit.load(admission / 'cpu_lock.json'), 'CPU/RAM/IRQ')
        for stage in ('before_workload', 'after_workload'):
            audit.check(audit.load(admission / f'host_policy_{stage}.json') == policy, 'per-run host policy')
            actual_budget = audit.load(admission / f'background_budget_{stage}.json')
            audit.check(all(actual_budget[field] == budget[field] for field in ('cpu_max', 'cpus', 'io_max')), 'background budget')
        audit.check(not (admission / 'environment_invalid.json').exists(), 'no operational rejection')
        audit.check(audit.load(admission / 'runtime_wait.json')['status'] == 'ready', 'admission')
        for filename in ('allocation.json', 'allocation_before_workload.json'):
            audit.check(audit.load(run / filename) == allocation, 'container allocation')
        startup = audit.load(run / 'startup.json')
        audit.check(all(state['running'] for state in startup.values()), 'startup running')
        audit.check(startup['/rcd-controller']['command'] == ['ryu-manager', '--default-log-level', '30',
                    '--ofp-tcp-listen-port', '6653', 'rcd_controller.app'], 'controller WARNING30')
        meta = audit.load(run / 'meta.json')
        audit.check(meta['proto'] == 'mqtt' and meta['seconds'] == 60 and meta['duplex_rate'], 'common workload')
        # Direct B1 does not emit this optional field; exact invocation above verifies the flag.
        audit.check('--mqtt-criu-compat' in command_for(out, rep, branch, arm), 'MQTT compatibility invocation')
        if 'mqtt_criu_compat' in meta:
            audit.check(meta['mqtt_criu_compat'], 'MQTT compatibility metadata')
        for name in ('meta.json', 'a1.pcap', 'mqtt.attempts.csv', 'mqtt.enqueued.csv', 'mqtt.received.csv', 'mqtt_client.json'):
            audit.check(f'{key}/{name}' in raw, 'required hashed artifact: ' + name)
        client = audit.load(run / 'mqtt_client.json')
        audit.check((client['size'], client['rate'], client['seconds'], client['drain_s']) == (1000, 150, 58, 5), 'locked witness scale')
        audit.check(client['role'] == 'publisher_and_subscriber_same_connection', 'client role')
        replay = application(run)
        audit.compare(apps[key], replay, 'application replay')
    rows = audit.load(out / 'metrics.json')
    pairs = {(branch, rep) for rep, branch, arm in plan if arm == 'redirect'}
    audit.check(len(rows) == len(pairs) and {(row['branch'], row['rep']) for row in rows} == pairs, 'network pair inventory')
    for row in rows:
        branch, rep = row['branch'], row['rep']
        red, ctrl = (out / branch / arm / f'mqtt_r{rep}' for arm in ('redirect', 'control'))
        replay = json.loads(json.dumps(network(red, ctrl), default=lambda value: value.item()))
        audit.compare(row['network'], replay, 'network/wire/KS replay')
        app_ok = all(all(apps[f'{branch}/{arm}/mqtt_r{rep}']['checks'].values()) for arm in ('redirect', 'control'))
        checks = {**replay['checks'], 'application_and_control': app_ok}
        audit.compare(row['functional_checks'], checks, 'functional replay')
        audit.check(row['functional_ready'] == all(checks.values()), 'functional verdict')
        audit.check(row['candidate_pass'] == (all(checks.values()) and all(replay.get('budgets', {'missing': False}).values())), 'candidate verdict')
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    audit.check(all(not state['State']['Running'] and not state['State']['OOMKilled'] for state in states), 'stopped/no OOM')
    receipt = {'status': 'PASS', 'checked_at': time.time(), 'checks': audit.checks, 'phase': phase,
               'raw_hashes_verified': len(raw), 'source_hashes_verified': len(manifest['source_hashes']),
               'runs_verified': len(plan), 'application_ledgers_replayed': len(apps), 'network_pairs_replayed': len(rows),
               'attempts': sum(app['attempts'] for app in apps.values()), 'received': sum(app['received'] for app in apps.values()),
               'functional_ready': all(row['functional_ready'] for row in rows),
               'candidate_pairs_passed': sum(row['candidate_pass'] for row in rows),
               'official_N': 0, 'containers_stopped_no_oom': True}
    with (out / 'review_audit.json').open('x') as fh:
        json.dump(receipt, fh, indent=2)
        fh.write('\n')
    print(json.dumps(receipt))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--phase', choices=('preflight', 'pilot'), required=True)
    args = parser.parse_args()
    main(args.root, args.phase)
