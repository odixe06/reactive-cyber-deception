"""Audit A source/raw/locked resources, replay all four-role ledgers and network outcomes."""
import argparse
import json
from pathlib import Path
import subprocess
import time

from experiments.exp1_spe.a_isolation_analysis import PROTOCOL, application, network
from experiments.exp1_spe.a_isolation_campaign import make_plan
from scripts.audits import audit_exp1_spe_f_pilot_20261113 as audit


def main(out, phase):
    out = out.resolve()
    manifest, raw = audit.load(out / 'manifest.json'), audit.load(out / 'artifact_hashes.json')
    plan = make_plan(phase)
    audit.check(manifest['phase'] == phase and manifest['plan'] == [list(case) for case in plan], 'plan')
    audit.check(manifest['protocol'] == PROTOCOL and manifest['baseline_imports'] == 0, 'protocol/no imports')
    for name, expected in manifest['source_hashes'].items():
        audit.check(audit.digest(out / 'source' / name) == expected, 'source snapshot: ' + name)
        audit.check(audit.digest(audit.ROOT / name) == expected, 'current source: ' + name)
    for name, expected in raw.items():
        audit.check(audit.digest(out / name) == expected, 'raw: ' + name)
    completion = audit.load(out / 'completion_audit.json')
    audit.check(completion['phase'] == phase and completion['trial_runs'] == len(plan) and completion['official_N'] == 0
                and completion['status'] == 'WORKFLOW_COMPLETE_REVIEW_REQUIRED', 'completion')
    policy = audit.load(out / 'source/experiments/exp1/host_policy.json')
    profile, budget = manifest['resource_profile'], audit.load(out / 'background_budget_campaign_start.json')
    for stage in ('campaign_start', 'measurement_end', 'campaign_end'):
        audit.check(audit.load(out / f'host_policy_{stage}.json') == policy, 'host policy: ' + stage)
    expected_allocation = {name: {'cpuset': cpus, 'memory': memory, 'memory_swap': memory, 'image': manifest['images'][name]}
        for name, cpus, memory in (('/rcd-controller', '2', 2 * 2**30), ('/rcd-lab', '4-7', 6 * 2**30), ('/rcd-ids', '4-7', 2**30))}
    apps = audit.load(out / 'application.json')
    audit.check(set(apps) == {f'{branch}/{arm}/ssh_r{rep}' for rep, branch, arm in plan}, 'application inventory')
    for rep, branch, arm in plan:
        key = f'{branch}/{arm}/ssh_r{rep}'
        run, admission = out / key, out / f'admission_{branch}_{arm}_ssh_r{rep}'
        audit.check(audit.load(run / 'cpu_lock.json') == profile == audit.load(admission / 'cpu_lock.json'), 'CPU/RAM/IRQ/partition')
        for stage in ('before_workload', 'after_workload'):
            audit.check(audit.load(admission / f'host_policy_{stage}.json') == policy, 'per-run host policy')
            actual = audit.load(admission / f'background_budget_{stage}.json')
            audit.check(all(actual[field] == budget[field] for field in ('cpu_max', 'cpus', 'io_max')), 'background budget')
        audit.check(not (admission / 'environment_invalid.json').exists(), 'no operational rejection')
        audit.check(audit.load(admission / 'runtime_wait.json')['status'] == 'ready', 'thermal admission')
        for name in ('allocation.json', 'allocation_before_workload.json'):
            audit.check(audit.load(run / name) == expected_allocation, 'container allocation')
        startup = audit.load(run / 'startup.json')
        audit.check(all(value['running'] for value in startup.values()), 'startup running')
        audit.check(startup['/rcd-controller']['command'] == ['ryu-manager', '--default-log-level', '30', '--ofp-tcp-listen-port', '6653', 'rcd_controller.app'], 'WARNING30')
        invocation = audit.load(run / 'invocation.json')
        offset = None if arm == 'redirect' else apps[f'{branch}/redirect/ssh_r{rep}']['cut'] - apps[f'{branch}/redirect/ssh_r{rep}']['start']
        expected = ['docker', 'exec', '-e', f'RCD_A_BRANCH={branch}', '-e', 'RCD_DUPLEX_RATE=1']
        if offset is not None:
            expected += ['-e', f'RCD_A_CONTROL_OFFSET={offset}']
        expected += ['rcd-lab', 'python3', '/work/lab/exp1_spe_a_isolation.py', '--proto', 'ssh', '--seconds', '60', '--out', f'/work/{run.relative_to(audit.ROOT)}']
        audit.check(invocation == {'argv': expected, 'exit_code': 0}, 'exact invocation')
        meta = audit.load(run / 'meta.json')
        audit.check(meta['branch'] == branch and meta['seconds'] == 60 and meta['control_offset'] == (None if offset is None else str(offset)), 'workload')
        for name in ('meta.json', 'a1.pcap', 'l1.pcap', 'h1.pcap', 'h2.pcap', 'vlegit.pcap', 'hlegit.pcap', 'endpoints.json', 'relay.jsonl'):
            audit.check(f'{key}/{name}' in raw, 'required hashed artifact: ' + name)
        for role in PROTOCOL['roles']:
            for suffix in ('.csv', '.requests.csv'):
                audit.check(f'{key}/{role}{suffix}' in raw, 'role ledger hashed')
        replay = json.loads(json.dumps(application(run)))
        audit.compare(apps[key], replay, 'application endpoint/state replay')
    metrics = audit.load(out / 'metrics.json')
    audit.check(len(metrics) == len(plan) // 2, 'pair inventory')
    for row in metrics:
        branch, rep = row['branch'], row['rep']
        red, control = (out / branch / arm / f'ssh_r{rep}' for arm in ('redirect', 'control'))
        replay = json.loads(json.dumps(network(red, control), default=lambda value: value.item()))
        audit.compare(row['network'], replay, 'network/wire/KS replay')
        r, c = (apps[f'{branch}/{arm}/ssh_r{rep}'] for arm in ('redirect', 'control'))
        expected = r['expected_branch_behavior'] and c['expected_branch_behavior']
        candidate = branch == 'f_a' and expected and r['isolation_pass'] and all(all(value['checks'].values()) for value in replay.values())
        audit.check(row['expected_branch_behavior'] == expected and row['isolation_pass'] == r['isolation_pass']
                    and row['candidate_pass'] == candidate, 'verdict replay')
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    audit.check(all(not state['State']['Running'] and not state['State']['OOMKilled'] for state in states), 'stopped/no OOM')
    receipt = {'status': 'PASS', 'checked_at': time.time(), 'checks': audit.checks, 'phase': phase,
               'raw_hashes_verified': len(raw), 'source_hashes_verified': len(manifest['source_hashes']),
               'runs_verified': len(plan), 'role_ledgers_replayed': 4 * len(apps), 'network_pairs_replayed': len(metrics),
               'all_expected_branch_behavior': all(row['expected_branch_behavior'] for row in metrics),
               'a_isolation_pairs_passed': sum(row['isolation_pass'] for row in metrics if row['branch'] == 'f_a'),
               'candidate_pairs_passed': sum(row['candidate_pass'] for row in metrics), 'official_N': 0}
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
