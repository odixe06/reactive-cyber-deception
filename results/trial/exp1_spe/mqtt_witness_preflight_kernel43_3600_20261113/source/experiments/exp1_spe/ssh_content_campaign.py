"""SSH file-read application suite: two-run functional preflight, then a separate fresh N2 pilot."""
import argparse
import json
import os
from pathlib import Path
import random
import shutil
import statistics
import subprocess
import sys
import time

from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1_spe.baseline_campaign import IMAGES, LIMITS, ROOT, digest, verify_runtime, write
from experiments.exp1_spe.content import application_report
from experiments.exp1_spe.pilot_d_h2_campaign import ledger_checks
from experiments.exp1_spe.pilot_f_campaign import require_fresh_output, verify_sources
from experiments.exp1_spe.ssh_content_analysis import run_pair
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.run_exp1 import HostMonitor, cpu_package_temperature_sensor

PROTOCOL = json.loads(Path(__file__).with_name('ssh_content_protocol.json').read_text())


def make_plan(phase):
    selected = PROTOCOL[phase]
    rng, plan = random.Random(selected['seed']), []
    for rep in range(1, selected['reps'] + 1):
        branches = list(selected['branches'])
        rng.shuffle(branches)
        for branch in branches:
            arms = list(PROTOCOL['arms'])
            rng.shuffle(arms)
            plan.extend((rep, branch, arm) for arm in arms)
    return plan


def command_for(out, rep, branch, arm):
    config = 'baseline' if branch == 'b1' else 'trial/proxy_fast'
    script = 'exp1_spe_ssh_content_b1.py' if branch == 'b1' else 'exp1_spe_ssh_content.py'
    command = [sys.executable, '-B', '-u', '-m', 'experiments.exp1_spe.run', '--protos', 'ssh',
               '--start-rep', str(rep), '--reps', str(rep), '--seconds', '60', '--out', str(out / branch / arm),
               '--config', f"experiments/exp1_spe/{config}/{'controller' if arm == 'redirect' else 'control'}.yaml",
               '--script', script, '--h2-streams', '16', '--duplex-rate', '--mqtt-criu-compat', '--h2-max-requests', '100000']
    return command + (['--honey-blob'] if branch == 'f_d' else [])


def app_checks(report):
    return {**ledger_checks(report), 'nonce_matches': report['nonce_mismatches'] == 0,
            'server_counter_preserved': report['server_counter_mismatches'] == 0}


def main(out, phase):
    require_fresh_output(out)
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.chdir(ROOT)
    os.sched_setaffinity(0, set(range(8, 16)))
    verify_cpu_lock(out)
    profile = json.loads((out / 'cpu_lock.json').read_text())
    if profile['cpu_partition'] != 'root' or profile['exclusive_cpus_effective'] != '2-7':
        raise RuntimeError('Exclusive CPU2-7 partition required')
    verify_runtime(out, profile, 'campaign_start')
    images = json.loads(subprocess.check_output(
        ['docker', 'image', 'inspect', 'rcd/controller:dev', 'rcd/lab:dev', 'rcd/ids:dev'], text=True))
    if dict(zip(('/rcd-controller', '/rcd-lab', '/rcd-ids'), (x['Id'] for x in images))) != IMAGES:
        raise RuntimeError('Pinned images differ')
    paths = [ROOT / name for name in ('compose.yaml', 'environment.yml', 'experiments/compose.locked.yaml',
             'experiments/cpu_lock.py', 'experiments/measurement_limits.json', 'ids/run.sh', 'scripts/lock_cpus.sh',
             'scripts/exp1_cpu_frequency.py', 'scripts/exp1_kaggle_budget.py', 'scripts/exp1_scheduler_partition.py',
             'experiments/exp1/baseline/snort.rules')]
    for directory in ('experiments/exp1', 'experiments/exp1_spe', 'lab', 'rcd/netexp', 'controller/rcd_controller'):
        paths += [p for p in (ROOT / directory).rglob('*') if p.is_file() and p.suffix in ('.py', '.yaml', '.json')]
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in sorted(set(paths))}
    for name in hashes:
        target = out / 'source' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    plan = make_plan(phase)
    write(out / 'manifest.json', {'classification': 'trial_application_suite', 'phase': phase,
          'protocol': PROTOCOL, 'plan': plan, 'source_hashes': hashes, 'resource_profile': profile, 'images': IMAGES,
          'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(), 'kernel': os.uname().release,
          'python': sys.version, 'baseline_imports': 0, 'started_at': time.time()})
    for rep, branch, arm in plan:
        verify_sources(out, hashes)
        admission = out / f'admission_{branch}_{arm}_ssh_r{rep}'
        admission.mkdir()
        if not wait_until_cool(cpu_package_temperature_sensor(), LIMITS, admission / 'runtime_wait.json'):
            raise RuntimeError('Admission rejected; no retry')
        verify_runtime(admission, profile, 'before_workload')
        monitor = HostMonitor(admission / 'host_samples.csv', temperature_limit_c=LIMITS['max_cpu_package_c'])
        monitor.start()
        command = command_for(out, rep, branch, arm)
        print(f'START {branch}/{arm}/ssh_r{rep}', flush=True)
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=1300)
        finally:
            monitor.stop.set()
            monitor.join(timeout=5)
        (admission / 'runner.log').write_text(result.stdout + result.stderr)
        write(admission / 'invocation.json', {'argv': command, 'exit_code': result.returncode})
        print(result.stdout + result.stderr, flush=True)
        verify_runtime(admission, profile, 'after_workload')
        if result.returncode or f'ssh_r{rep}: exit=0' not in result.stdout:
            raise RuntimeError('Runner/harness rejected; preserve raw, no retry')
        run = out / branch / arm / f'ssh_r{rep}'
        for name in ('meta.json', 'a1.pcap', 'controller/events.csv', 'controller/samples.csv',
                     'allocation.json', 'allocation_before_workload.json', 'startup.json', 'cpu_lock.json',
                     'host_samples.csv', 'lab_stdout.txt'):
            if not (run / name).is_file() or not (run / name).stat().st_size:
                raise RuntimeError(f'Missing artifact: {run / name}')
        verify_sources(out, hashes)
    verify_runtime(out, profile, 'measurement_end')
    apps, rows = {}, []
    for rep, branch, arm in plan:
        run = out / branch / arm / f'ssh_r{rep}'
        key = f'{branch}/{arm}/ssh_r{rep}'
        if all((run / name).is_file() for name in ('content_hashes.json', 'content.csv', 'content.requests.csv')):
            apps[key] = application_report(run)
            apps[key]['checks'] = {**app_checks(apps[key]), 'client_exit_zero': json.loads((run / 'meta.json').read_text())['client_exit'] == 0}
        else:
            apps[key] = {'verdict': 'N/A', 'reason': 'application output missing; outcome retained', 'checks': {'output_present': False}}
    for rep, branch, arm in plan:
        if arm != 'redirect':
            continue
        red, control = (out / branch / selected / f'ssh_r{rep}' for selected in ('redirect', 'control'))
        network = run_pair(red, control)
        app, ctrl = (apps[f'{branch}/{selected}/ssh_r{rep}'] for selected in ('redirect', 'control'))
        functional = {**network['functional_checks'], 'application_and_control': all(app['checks'].values()) and all(ctrl['checks'].values()),
                      'control_all_real': ctrl.get('phases', {}).get('uncut', {}).get('real', 0) == ctrl.get('terminal', -1)}
        if branch == 'f_d':
            post = app.get('phases', {}).get('after', {})
            functional.update(real_before_cut=app.get('phases', {}).get('before', {}).get('real', 0) > 0,
                honey_after_cut=post.get('honey', 0) > 0,
                no_postcut_real_other_or_failure=all(post.get(key, -1) == 0 for key in ('real', 'other', 'failed')))
        rows.append({'branch': branch, 'rep': rep, 'network': network, 'functional_checks': functional,
                     'functional_ready': all(functional.values())})
    if phase == 'pilot':
        f_times = [row['network'].get('agent_wall_s') for row in rows if row['branch'] == 'f' and row['network'].get('agent_wall_s') is not None]
        noD = all(all(value['checks'].values()) and value.get('phases', {}).get('after', {}).get('real', 0) > 0
                  for key, value in apps.items() if key.startswith(('b1/redirect/', 'f/redirect/')))
        for row in rows:
            if row['branch'] == 'f_d':
                wall = row['network'].get('agent_wall_s')
                row['D_extra_checks'] = {'noD_positive_controls': noD,
                    'agent_wall_overhead_le_10ms': bool(f_times) and wall is not None and wall <= statistics.median(f_times) + .010}
                row['D_candidate_pass'] = row['functional_ready'] and all(row['D_extra_checks'].values()) and all(row['network'].get('budget_checks', {'missing': False}).values())
    write(out / 'application.json', apps)
    write(out / 'metrics.json', rows)
    lines = [f'# SSH content {phase} — trial', '',
             'One authenticated SSH-in-TLS channel, depth4, reopen262144-byte file per request; server-to-client bulk.', '',
             '| Branch | Rep | Functional ready | ΔRTT ms | ΔTh % | D candidate |', '|---|---:|---|---:|---:|---|']
    for row in rows:
        lines.append(f"| {row['branch']} | {row['rep']} | {row['functional_ready']} | {row['network'].get('d_rtt_ms')} | {row['network'].get('d_th_pct')} | {row.get('D_candidate_pass', 'N/A')} |")
    lines += ['', 'Functional preflight is not module selection or performance acceptance. No automatic next phase.',
              'All app/method failures retained; requests before cut that finish afterwards remain inflight.',
              'Counter/nonce scope does not cover retained file descriptors/cache or broader business state.',
              'Fresh trial only; no imports into baseline120. KS descriptive; empirical p N/A at N1/N2.']
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    verify_sources(out, hashes)
    verify_runtime(out, profile, 'campaign_end')
    subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=True)
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    if any(s['State']['Running'] or s['State']['OOMKilled'] for s in states):
        raise RuntimeError('Cleanup/OOM check failed')
    write(out / 'completion_audit.json', {'status': 'WORKFLOW_COMPLETE_REVIEW_REQUIRED', 'trial_runs': len(plan),
          'phase': phase, 'official_N': 0, 'finished_at': time.time()})
    write(out / 'artifact_hashes.json', {str(p.relative_to(out)): digest(p) for p in sorted(out.rglob('*'))
          if p.is_file() and 'source' not in p.relative_to(out).parts and p.name not in ('pipeline.log', 'artifact_hashes.json')})
    print('EXP1_SPE_SSH_CONTENT_' + phase.upper() + '_COMPLETE', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--phase', choices=('preflight', 'pilot'), required=True)
    parser.add_argument('--plan-only', action='store_true')
    args = parser.parse_args()
    if args.plan_only:
        print(json.dumps({'protocol': PROTOCOL, 'phase': args.phase, 'plan': make_plan(args.phase)}, indent=2))
    else:
        require_fresh_output(args.out)
        try:
            main(args.out, args.phase)
        except BaseException as exc:
            if args.out.exists():
                write(args.out / 'failure.json', {'error': repr(exc), 'recorded_at': time.time(), 'official_N': 0, 'auto_retry': False})
            subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=False)
            raise
