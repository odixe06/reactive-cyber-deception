"""Audit SSH content raw/guards and replay outcomes, optionally assert performance budgets."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import statistics
import subprocess
import time

from scripts.audits import audit_exp1_spe_f_pilot_20261113 as audit
from experiments.exp1_spe.content import application_report
from experiments.exp1_spe.ssh_content_analysis import run_pair
from experiments.exp1_spe.ssh_content_campaign import app_checks, command_for, make_plan


def main(out, phase, assert_budget=False):
    out = out.resolve()
    manifest = audit.load(out / 'manifest.json')
    plan = make_plan(phase)
    audit.check(manifest['phase'] == phase and manifest['plan'] == [list(case) for case in plan], 'plan')
    for name, sha in manifest['source_hashes'].items():
        audit.check(audit.digest(out / 'source' / name) == sha, 'snapshot: ' + name)
        audit.check(audit.digest(audit.ROOT / name) == sha, 'current source: ' + name)
    raw = audit.load(out / 'artifact_hashes.json')
    for name, sha in raw.items():
        audit.check(audit.digest(out / name) == sha, 'raw: ' + name)
    policy = audit.load(out / 'source/experiments/exp1/host_policy.json')
    profile = manifest['resource_profile']
    for stage in ('campaign_start', 'measurement_end', 'campaign_end'):
        audit.check(audit.load(out / f'host_policy_{stage}.json') == policy, stage)
    expected_allocation = {name: {'cpuset': cpus, 'memory': memory, 'memory_swap': memory,
                                 'image': manifest['images'][name]}
        for name, cpus, memory in (('/rcd-controller', '2', 2 * 2**30),
                                  ('/rcd-lab', '4-7', 6 * 2**30), ('/rcd-ids', '4-7', 2**30))}
    expected_budget = audit.load(out / 'background_budget_campaign_start.json')
    apps = audit.load(out / 'application.json')
    fixture_sha = hashlib.sha256(random.Random(20261106).randbytes(262144)).hexdigest()
    for rep, branch, arm in plan:
        run = out / branch / arm / f'ssh_r{rep}'
        admission = out / f'admission_{branch}_{arm}_ssh_r{rep}'
        audit.check(audit.load(admission / 'invocation.json') == {
            'argv': command_for(out, rep, branch, arm), 'exit_code': 0}, 'invocation')
        audit.check(audit.load(run / 'cpu_lock.json') == profile == audit.load(admission / 'cpu_lock.json'), 'CPU/RAM/IRQ')
        for stage in ('before_workload', 'after_workload'):
            audit.check(audit.load(admission / f'host_policy_{stage}.json') == policy, 'per-run policy')
            budget = audit.load(admission / f'background_budget_{stage}.json')
            audit.check(all(budget[key] == expected_budget[key] for key in ('cpu_max', 'cpus', 'io_max')), 'background budget')
        audit.check(not (admission / 'environment_invalid.json').exists(), 'operational rejection')
        audit.check(audit.load(admission / 'runtime_wait.json')['status'] == 'ready', 'admission')
        for name in ('allocation.json', 'allocation_before_workload.json'):
            audit.check(audit.load(run / name) == expected_allocation, 'allocation')
        startup = audit.load(run / 'startup.json')
        audit.check(all(value['running'] for value in startup.values()), 'startup')
        audit.check(startup['/rcd-controller']['command'] == ['ryu-manager', '--default-log-level', '30',
            '--ofp-tcp-listen-port', '6653', 'rcd_controller.app'], 'CLI')
        meta = audit.load(run / 'meta.json')
        audit.check(meta['proto'] == 'ssh' and meta['seconds'] == 60 and meta['duplex_rate'], 'workload')
        fixture = audit.load(run / 'content_hashes.json')
        audit.check(fixture['success_status'] == 'ok' and fixture['read_mode'] == 'reopen_per_request', 'read semantics')
        audit.check(fixture['honey'] == (fixture_sha if branch == 'f_d' else None), 'honey fixture')
        report = application_report(run)
        report['checks'] = {**app_checks(report), 'client_exit_zero': meta['client_exit'] == 0}
        audit.compare(apps[f'{branch}/{arm}/ssh_r{rep}'], report, 'application replay')
    rows = audit.load(out / 'metrics.json')
    expected_pairs = {(branch, rep) for rep, branch, arm in plan if arm == 'redirect'}
    audit.check(len(rows) == len(expected_pairs) and {(row['branch'], row['rep']) for row in rows} == expected_pairs,
                'all planned network pairs exactly once')
    failed_budgets = {}
    for row in rows:
        branch, rep = row['branch'], row['rep']
        red, control = (out / branch / arm / f'ssh_r{rep}' for arm in ('redirect', 'control'))
        replay = run_pair(red, control)
        # JSON normalizes the tuple connection identities written by the analyzer.
        replay = json.loads(json.dumps(replay))
        audit.compare(row['network'], replay, 'network replay')
        app, ctrl = (apps[f'{branch}/{arm}/ssh_r{rep}'] for arm in ('redirect', 'control'))
        functional = {**replay['functional_checks'], 'application_and_control': all(app['checks'].values()) and all(ctrl['checks'].values()),
                      'control_all_real': ctrl['phases']['uncut']['real'] == ctrl['terminal']}
        if branch == 'f_d':
            post = app['phases']['after']
            functional.update(real_before_cut=app['phases']['before']['real'] > 0, honey_after_cut=post['honey'] > 0,
                              no_postcut_real_other_or_failure=post['real'] == post['other'] == post['failed'] == 0)
        audit.compare(row['functional_checks'], functional, 'functional checks')
        audit.check(row['functional_ready'] == all(functional.values()), 'functional readiness')
        failed_budgets[f'{branch}/ssh_r{rep}'] = [key for key, value in replay.get('budget_checks', {'missing': False}).items() if not value]
    if phase == 'pilot':
        f_walls = [audit.load(out / 'f/redirect' / f'ssh_r{rep}' / 'migrate.json')['wall_s']
                   for rep in sorted({rep for rep, _, _ in plan})]
        no_d_apps = [apps[f'{branch}/redirect/ssh_r{rep}']
                    for branch, rep in expected_pairs if branch in ('b1', 'f')]
        no_d = len(no_d_apps) == 4 and all(all(app['checks'].values()) and app['phases']['after']['real'] > 0
                                         for app in no_d_apps)
        for row in rows:
            if row['branch'] != 'f_d':
                continue
            wall = audit.load(out / 'f_d/redirect' / f"ssh_r{row['rep']}" / 'migrate.json')['wall_s']
            extra = {'noD_positive_controls': no_d,
                     'agent_wall_overhead_le_10ms': wall <= statistics.median(f_walls) + .010}
            audit.compare(row['D_extra_checks'], extra, 'D independent extra checks')
            audit.check(row['D_candidate_pass'] == (row['functional_ready'] and all(extra.values())
                         and not failed_budgets[f"f_d/ssh_r{row['rep']}"]), 'D candidate replay')
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    audit.check(all(not state['State']['Running'] and not state['State']['OOMKilled'] for state in states), 'cleanup/noOOM')
    result = {'status': 'PASS', 'checked_at': time.time(), 'checks': audit.checks, 'phase': phase,
              'raw_hashes_verified': len(raw), 'source_hashes_verified': len(manifest['source_hashes']),
              'runs_verified': len(plan), 'application_ledgers_replayed': len(apps), 'network_pairs_replayed': len(rows),
              'attempts': sum(app['attempted'] for app in apps.values()), 'terminal': sum(app['terminal'] for app in apps.values()),
              'functional_ready': all(row['functional_ready'] for row in rows), 'failed_budgets': failed_budgets,
              'D_candidates_passed': sum(row.get('D_candidate_pass', False) for row in rows),
              'official_N': 0, 'containers_stopped_no_oom': True}
    receipt = out / 'review_audit.json'
    if not receipt.exists():
        receipt.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)
    if assert_budget:
        assert not any(failed_budgets.values()), f'PERFORMANCE_BUDGET_FAIL: {failed_budgets}'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--phase', choices=('preflight', 'pilot'), required=True)
    parser.add_argument('--assert-budget', action='store_true')
    args = parser.parse_args()
    main(args.root, args.phase, args.assert_budget)
