"""Exp1 encrypted full/ablation: preflight N1, pilot N2, campaign (primary20/suite5). Fresh roots, no retry/import."""
import argparse
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time

from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.host_policy import verify_host_policy
from experiments.exp1.resources import verify_allocation, verify_startup
from experiments.exp1_spe.baseline_campaign import IMAGES, LIMITS, ROOT, digest, verify_runtime, write
from experiments.exp1_spe.pilot_f_campaign import verify_sources
from experiments.exp1_spe.run import COMPOSE_FILE, CONTROLLER_CMD, IDS_RULES
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.run_exp1 import HostMonitor, cpu_package_temperature_sensor, fresh_run_dir, sh, start_stack

PROTOCOL = json.loads(Path(__file__).with_name('full_protocol.json').read_text())
RUN_OPTIONS = ['--h2-streams', '16', '--duplex-rate', '--mqtt-criu-compat', '--h2-max-requests', '100000']
SOURCE_PATHS = ('compose.yaml', 'environment.yml', 'experiments/compose.locked.yaml', 'experiments/cpu_lock.py',
                'experiments/measurement_limits.json', 'ids/run.sh', 'scripts/lock_cpus.sh', 'scripts/exp1_cpu_frequency.py',
                'scripts/exp1_kaggle_budget.py', 'scripts/exp1_scheduler_partition.py', 'experiments/exp1/baseline/snort.rules')


def blocks_for(phase, workload):
    selected = PROTOCOL['phases'][phase]
    return selected['suite_blocks'] if PROTOCOL['workloads'][workload]['suite'] else selected['primary_blocks']


def make_plan(phase, start_block=1):
    """Whole plan from the phase seed, then filtered, so a continuation root keeps the original order."""
    selected = PROTOCOL['phases'][phase]
    rng, plan = random.Random(selected['seed']), []
    for block in range(1, max(selected['primary_blocks'], selected['suite_blocks']) + 1):
        cells = [(workload, branch) for workload in PROTOCOL['workloads'] if block <= blocks_for(phase, workload)
                 for branch in PROTOCOL['branches']]
        rng.shuffle(cells)
        for workload, branch in cells:
            arms = ['redirect', 'control']
            if workload != 'a_suite':
                rng.shuffle(arms)
            plan.extend((block, workload, branch, arm) for arm in arms)
    return [item for item in plan if item[0] >= start_block]


def run_dir(out, block, workload, branch, arm):
    return out / branch / workload / arm / f"{PROTOCOL['workloads'][workload]['proto']}_r{block}"


def runner_command(out, block, workload, branch, arm):
    spec, cfg = PROTOCOL['workloads'][workload], PROTOCOL['branches'][branch]
    command = [sys.executable, '-B', '-u', '-m', 'experiments.exp1_spe.run', '--protos', spec['proto'],
               '--start-rep', str(block), '--reps', str(block), '--seconds', '60',
               '--out', str(out / branch / workload / arm),
               '--config', f"experiments/exp1_spe/{cfg['config_dir']}/{'controller' if arm == 'redirect' else 'control'}.yaml",
               '--script', spec['script'], *RUN_OPTIONS, '--a-mode', cfg['a_mode']]
    return command + (['--honey-blob'] if cfg['honey_blob'] else [])


def run_a_suite(run, branch, offset):
    """As a_isolation_campaign.run_one, with the branch's controller config and D overlay."""
    if not fresh_run_dir(run):
        raise RuntimeError('Fresh-only A suite; no resume/overwrite')
    cfg = PROTOCOL['branches'][branch]
    env = {'RUN_DIR': f'./{run.relative_to(ROOT)}', 'COMPOSE_FILE': COMPOSE_FILE, 'IDS_RULES': IDS_RULES,
           'RCD_CONFIG': f"experiments/exp1_spe/{cfg['config_dir']}/{'controller' if offset is None else 'control'}.yaml"}
    if not start_stack(run, env):
        raise RuntimeError('Stack start failed; no traffic')
    verify_startup(run, IMAGES, CONTROLLER_CMD)
    verify_cpu_lock(run)
    command = ['docker', 'exec', '-e', f"RCD_A_BRANCH={cfg['a_suite_branch']}", '-e', 'RCD_DUPLEX_RATE=1',
               '-e', f"RCD_HONEY_BLOB={int(cfg['honey_blob'])}"]
    if offset is not None:
        command += ['-e', f'RCD_A_CONTROL_OFFSET={offset}']
    command += ['rcd-lab', 'python3', '/work/lab/exp1_spe_a_isolation.py', '--proto', 'ssh', '--seconds', '60',
                '--out', f'/work/{run.relative_to(ROOT)}']
    monitor = HostMonitor(run / 'host_samples.csv', temperature_limit_c=LIMITS['max_cpu_package_c'])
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
    for name in ('meta.json', 'a1.pcap', 'l1.pcap', 'endpoints.json', 'relay.jsonl', 'controller/events.csv', 'startup.json'):
        if not (run / name).is_file() or not (run / name).stat().st_size:
            raise RuntimeError(f'Missing harness artifact {run / name}')


def run_cell(out, block, workload, branch, arm, admission, offsets):
    run = run_dir(out, block, workload, branch, arm)
    if PROTOCOL['workloads'][workload]['kind'] == 'a_suite':
        from experiments.exp1_spe.a_isolation_analysis import application
        if arm == 'control' and offsets.get((block, branch)) is None:
            write(admission / 'not_measurable.json', {'run': str(run), 'reason': 'redirect had no cut; own control N/A, failure retained'})
            return
        run_a_suite(run, branch, None if arm == 'redirect' else offsets[(block, branch)])
        if arm == 'redirect':
            app = application(run)
            offsets[(block, branch)] = None if app['cut'] is None else app['cut'] - app['start']
            if app['cut'] is None:
                write(admission / 'method_failure.json', {'run': str(run), 'reason': 'no cut', 'retry': False})
        return
    command = runner_command(out, block, workload, branch, arm)
    result = subprocess.run(command, capture_output=True, text=True, timeout=1300)
    (admission / 'runner.log').write_text(result.stdout + result.stderr)
    write(admission / 'invocation.json', {'argv': command, 'exit_code': result.returncode})
    print(result.stdout + result.stderr, flush=True)
    if result.returncode or f'{run.name}: exit=0' not in result.stdout:
        raise RuntimeError('Runner/harness rejected; preserve raw, no retry')
    for name in ('meta.json', 'a1.pcap', 'controller/events.csv', 'controller/samples.csv', 'allocation.json',
                 'allocation_before_workload.json', 'startup.json', 'cpu_lock.json', 'host_samples.csv', 'lab_stdout.txt'):
        if not (run / name).is_file() or not (run / name).stat().st_size:
            raise RuntimeError(f'Missing artifact: {run / name}')


def require_fresh(out, phase):
    base = ROOT / ('results/official/exp1_spe' if phase == 'campaign' else 'results/trial/exp1_spe')
    if not out.resolve().is_relative_to(base):
        raise RuntimeError(f'{phase} output must be under {base}')
    if out.exists() and any(path.name != 'pipeline.log' for path in out.iterdir()):
        raise RuntimeError('Fresh root required; no retry/resume in place')


def main(out, phase, start_block):
    require_fresh(out, phase)
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.chdir(ROOT)
    os.sched_setaffinity(0, set(range(8, 16)))
    verify_host_policy(out, 'campaign_start')
    verify_cpu_lock(out)
    profile = json.loads((out / 'cpu_lock.json').read_text())
    if profile['cpu_partition'] != 'root' or profile['exclusive_cpus_effective'] != '2-7':
        raise RuntimeError('Exclusive CPU2-7 root partition required')
    verify_runtime(out, profile, 'campaign_start')
    images = json.loads(subprocess.check_output(['docker', 'image', 'inspect', 'rcd/controller:dev', 'rcd/lab:dev', 'rcd/ids:dev'], text=True))
    if dict(zip(('/rcd-controller', '/rcd-lab', '/rcd-ids'), (value['Id'] for value in images))) != IMAGES:
        raise RuntimeError('Pinned images differ')
    paths = [ROOT / name for name in SOURCE_PATHS]
    for directory in ('experiments/exp1', 'experiments/exp1_spe', 'lab', 'rcd/netexp', 'controller/rcd_controller'):
        paths += [path for path in (ROOT / directory).rglob('*') if path.is_file() and path.suffix in ('.py', '.yaml', '.json')]
    hashes = {str(path.relative_to(ROOT)): digest(path) for path in sorted(set(paths))}
    for name in hashes:
        target = out / 'source' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    plan = make_plan(phase, start_block)
    write(out / 'manifest.json', {'classification': PROTOCOL['classification'][phase], 'phase': phase, 'start_block': start_block,
          'protocol': PROTOCOL, 'plan': plan, 'source_hashes': hashes, 'images': IMAGES, 'resource_profile': profile,
          'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(), 'kernel': os.uname().release,
          'python': sys.version, 'started_at': time.time(), 'imports': 0})
    offsets, completed = {}, []
    for block, workload, branch, arm in plan:
        verify_sources(out, hashes)
        admission = out / 'admission' / f'b{block:02d}_{workload}_{branch}_{arm}'
        admission.mkdir(parents=True)
        if not wait_until_cool(cpu_package_temperature_sensor(), LIMITS, admission / 'runtime_wait.json'):
            raise RuntimeError('Admission rejected; no retry')
        verify_runtime(admission, profile, 'before_workload')
        monitor = HostMonitor(admission / 'host_samples.csv', temperature_limit_c=LIMITS['max_cpu_package_c'])
        monitor.start()
        print(f'START b{block} {workload}/{branch}/{arm}', flush=True)
        try:
            run_cell(out, block, workload, branch, arm, admission, offsets)
        finally:
            monitor.stop.set()
            monitor.join(timeout=5)
        verify_runtime(admission, profile, 'after_workload')
        verify_sources(out, hashes)
        completed.append((block, workload, branch, arm))
        write(out / 'checkpoint.json', {'completed_runs': completed, 'complete_blocks': sorted(
            {b for b in {item[0] for item in plan} if all(item in completed for item in plan if item[0] == b)}),
            'note': 'Interrupted root: incomplete block excluded whole; fresh root resumes with --start-block'})
    verify_runtime(out, profile, 'measurement_end')
    verify_sources(out, hashes)
    verify_runtime(out, profile, 'campaign_end')
    subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=True)
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    if any(state['State']['Running'] or state['State']['OOMKilled'] for state in states):
        raise RuntimeError('Cleanup/OOM audit failed')
    write(out / 'completion_audit.json', {'status': 'WORKFLOW_COMPLETE_REVIEW_REQUIRED', 'phase': phase, 'runs': len(completed),
          'start_block': start_block, 'finished_at': time.time()})
    write(out / 'artifact_hashes.json', {str(path.relative_to(out)): digest(path) for path in sorted(out.rglob('*'))
          if path.is_file() and 'source' not in path.relative_to(out).parts and path.name not in ('pipeline.log', 'artifact_hashes.json')})
    print(f'EXP1_SPE_FULL_{phase.upper()}_COMPLETE', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--phase', choices=tuple(PROTOCOL['phases']), required=True)
    parser.add_argument('--start-block', type=int, default=1)
    parser.add_argument('--plan-only', action='store_true')
    args = parser.parse_args()
    if args.plan_only:
        print(json.dumps({'phase': args.phase, 'plan': make_plan(args.phase, args.start_block)}))
    else:
        require_fresh(args.out, args.phase)
        try:
            main(args.out, args.phase, args.start_block)
        except BaseException as exc:
            if args.out.exists():
                write(args.out / 'failure.json', {'error': repr(exc), 'recorded_at': time.time(), 'auto_retry': False,
                      'disposition': 'raw retained; current block excluded whole'})
            subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=False)
            raise
