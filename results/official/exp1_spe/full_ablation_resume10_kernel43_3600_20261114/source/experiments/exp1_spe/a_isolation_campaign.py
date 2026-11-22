"""Fresh A/noA preflight4 or pilot8. Locked Exp1 resources, no retry or official import."""
import argparse
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import time

from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.resources import verify_allocation, verify_startup
from experiments.exp1_spe.a_isolation_analysis import PROTOCOL, application, network
from experiments.exp1_spe.baseline_campaign import IMAGES, LIMITS, ROOT, digest, verify_runtime, write
from experiments.exp1_spe.pilot_f_campaign import require_fresh_output, verify_sources
from experiments.exp1_spe.run import COMPOSE_FILE, CONTROLLER_CMD, IDS_RULES
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.run_exp1 import HostMonitor, cpu_package_temperature_sensor, fresh_run_dir, sh, start_stack


def make_plan(phase):
    selected = PROTOCOL[phase]
    rng, plan = random.Random(selected['seed']), []
    for rep in range(1, selected['reps'] + 1):
        branches = list(selected['branches'])
        rng.shuffle(branches)
        for branch in branches:
            plan.extend((rep, branch, arm) for arm in PROTOCOL['arms'])
    return plan


def run_one(run, branch, offset):
    if not fresh_run_dir(run):
        raise RuntimeError('Fresh-only A suite; no resume/overwrite')
    config = 'controller' if offset is None else 'control'
    env = {'RUN_DIR': f'./{run.relative_to(ROOT)}', 'RCD_CONFIG': f'experiments/exp1_spe/trial/proxy_fast/{config}.yaml',
           'COMPOSE_FILE': COMPOSE_FILE, 'IDS_RULES': IDS_RULES}
    if not start_stack(run, env):
        raise RuntimeError('Stack start failed; no traffic')
    verify_startup(run, IMAGES, CONTROLLER_CMD)
    verify_cpu_lock(run)
    monitor = HostMonitor(run / 'host_samples.csv', temperature_limit_c=LIMITS['max_cpu_package_c'])
    command = ['docker', 'exec', '-e', f'RCD_A_BRANCH={branch}', '-e', 'RCD_DUPLEX_RATE=1']
    if offset is not None:
        command += ['-e', f'RCD_A_CONTROL_OFFSET={offset}']
    command += ['rcd-lab', 'python3', '/work/lab/exp1_spe_a_isolation.py', '--proto', 'ssh', '--seconds', '60',
                '--out', f'/work/{run.relative_to(ROOT)}']
    monitor.start()
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=180)
    finally:
        monitor.stop.set()
        monitor.join(timeout=5)
    (run / 'lab_stdout.txt').write_text(result.stdout + result.stderr)
    verify_allocation(run, IMAGES)
    verify_cpu_lock(run)
    sh('docker compose stop controller ids', env, check=False)
    subprocess.run(['docker', 'exec', 'rcd-lab', 'chown', '-R', f'{os.getuid()}:{os.getgid()}', f'/work/{run.relative_to(ROOT)}'], check=True)
    write(run / 'invocation.json', {'argv': command, 'exit_code': result.returncode})
    if result.returncode:
        raise RuntimeError(f'Lab harness failed: {run}; raw retained, no retry')
    for name in ('meta.json', 'a1.pcap', 'l1.pcap', 'h1.pcap', 'h2.pcap', 'vlegit.pcap', 'hlegit.pcap',
                 'endpoints.json', 'relay.jsonl', 'controller/events.csv', 'controller/samples.csv', 'startup.json',
                 'allocation.json', 'allocation_before_workload.json'):
        if not (run / name).is_file() or not (run / name).stat().st_size:
            raise RuntimeError(f'Missing harness artifact {run / name}')


def main(out, phase):
    require_fresh_output(out)
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.chdir(ROOT)
    os.sched_setaffinity(0, set(range(8, 16)))
    verify_cpu_lock(out)
    profile = json.loads((out / 'cpu_lock.json').read_text())
    if profile['cpu_partition'] != 'root' or profile['exclusive_cpus_effective'] != '2-7':
        raise RuntimeError('Exclusive CPU2-7 root partition required')
    verify_runtime(out, profile, 'campaign_start')
    images = json.loads(subprocess.check_output(['docker', 'image', 'inspect', 'rcd/controller:dev', 'rcd/lab:dev', 'rcd/ids:dev'], text=True))
    if dict(zip(('/rcd-controller', '/rcd-lab', '/rcd-ids'), (value['Id'] for value in images))) != IMAGES:
        raise RuntimeError('Pinned images differ')
    paths = [ROOT / name for name in ('compose.yaml', 'environment.yml', 'experiments/compose.locked.yaml',
             'experiments/cpu_lock.py', 'experiments/measurement_limits.json', 'ids/run.sh', 'scripts/lock_cpus.sh',
             'scripts/exp1_cpu_frequency.py', 'scripts/exp1_kaggle_budget.py', 'scripts/exp1_scheduler_partition.py',
             'experiments/exp1/baseline/snort.rules')]
    for directory in ('experiments/exp1', 'experiments/exp1_spe', 'lab', 'rcd/netexp', 'controller/rcd_controller'):
        paths += [path for path in (ROOT / directory).rglob('*') if path.is_file() and path.suffix in ('.py', '.yaml', '.json')]
    hashes = {str(path.relative_to(ROOT)): digest(path) for path in sorted(set(paths))}
    for name in hashes:
        target = out / 'source' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    plan = make_plan(phase)
    write(out / 'manifest.json', {'classification': 'trial_application_suite', 'phase': phase, 'protocol': PROTOCOL,
          'plan': plan, 'source_hashes': hashes, 'resource_profile': profile, 'images': IMAGES,
          'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(), 'kernel': os.uname().release,
          'started_at': time.time(), 'baseline_imports': 0})
    offsets = {}
    apps, metrics = {}, []
    for rep, branch, arm in plan:
        verify_sources(out, hashes)
        admission = out / f'admission_{branch}_{arm}_ssh_r{rep}'
        admission.mkdir()
        if not wait_until_cool(cpu_package_temperature_sensor(), LIMITS, admission / 'runtime_wait.json'):
            raise RuntimeError('Admission rejected; no retry')
        verify_runtime(admission, profile, 'before_workload')
        monitor = HostMonitor(admission / 'host_samples.csv', temperature_limit_c=LIMITS['max_cpu_package_c'])
        monitor.start()
        print(f'START {branch}/{arm}/ssh_r{rep}', flush=True)
        run = out / branch / arm / f'ssh_r{rep}'
        try:
            run_one(run, branch, None if arm == 'redirect' else offsets[(rep, branch)])
        finally:
            monitor.stop.set()
            monitor.join(timeout=5)
        verify_runtime(admission, profile, 'after_workload')
        verify_sources(out, hashes)
        app = application(run)
        apps[f'{branch}/{arm}/ssh_r{rep}'] = app
        write(out / 'application.json', apps)
        if arm == 'redirect':
            if app['cut'] is None:
                write(out / 'method_failure.json', {'run': str(run), 'reason': 'No cut; cannot define matched own-control new-client gate', 'retry': False})
                raise RuntimeError('Missing cut outcome preserved; matched-offset control not measurable')
            offsets[(rep, branch)] = app['cut'] - app['start']
        else:
            red = out / branch / 'redirect' / f'ssh_r{rep}'
            net = network(red, run)
            redirect_app = apps[f'{branch}/redirect/ssh_r{rep}']
            expected = redirect_app['expected_branch_behavior'] and app['expected_branch_behavior']
            metrics.append({'branch': branch, 'rep': rep, 'expected_branch_behavior': expected,
                            'isolation_pass': redirect_app['isolation_pass'], 'network': net,
                            'candidate_pass': branch == 'f_a' and expected and redirect_app['isolation_pass']
                                and all(all(value['checks'].values()) for value in net.values())})
            write(out / 'metrics.json', metrics)
    verify_runtime(out, profile, 'measurement_end')
    lines = [f'# A isolation {phase} — trial', '', '| Branch | Rep | Expected behavior | Isolation | Candidate |', '|---|---:|---|---|---|']
    lines += [f"| {row['branch']} | {row['rep']} | {row['expected_branch_behavior']} | {row['isolation_pass']} | {row['candidate_pass']} |" for row in metrics]
    lines += ['', 'SSH-only/source-IP fixture; no account identity/spoofing resistance/H2/MQTT proof.',
              'noA must divert legitimate clients to establish test sensitivity. All failures retained.',
              'Same locked Exp1 resources. Separate workload from B1/120; KS descriptive; no automatic next campaign.']
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    verify_sources(out, hashes)
    verify_runtime(out, profile, 'campaign_end')
    subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=True)
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    if any(state['State']['Running'] or state['State']['OOMKilled'] for state in states):
        raise RuntimeError('Cleanup/OOM audit failed')
    write(out / 'completion_audit.json', {'status': 'WORKFLOW_COMPLETE_REVIEW_REQUIRED', 'phase': phase, 'trial_runs': len(plan),
          'official_N': 0, 'finished_at': time.time()})
    write(out / 'artifact_hashes.json', {str(path.relative_to(out)): digest(path) for path in sorted(out.rglob('*'))
          if path.is_file() and 'source' not in path.relative_to(out).parts and path.name not in ('pipeline.log', 'artifact_hashes.json')})
    print('EXP1_SPE_A_ISOLATION_' + phase.upper() + '_COMPLETE', flush=True)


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
