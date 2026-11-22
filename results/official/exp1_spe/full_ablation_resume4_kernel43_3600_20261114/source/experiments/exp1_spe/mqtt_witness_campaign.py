"""Fresh MQTT receiver-witness preflight2; separate B1/F pilot8 after review."""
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
from experiments.exp1_spe.baseline_campaign import IMAGES, LIMITS, ROOT, digest, verify_runtime, write
from experiments.exp1_spe.mqtt_witness_analysis import application, network
from experiments.exp1_spe.pilot_f_campaign import require_fresh_output, verify_sources
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.run_exp1 import HostMonitor, cpu_package_temperature_sensor

PROTOCOL = json.loads(Path(__file__).with_name('mqtt_witness_protocol.json').read_text())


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
    script = 'exp1_spe_mqtt_witness_b1.py' if branch == 'b1' else 'exp1_spe_mqtt_witness.py'
    return [sys.executable, '-B', '-u', '-m', 'experiments.exp1_spe.run', '--protos', 'mqtt',
            '--start-rep', str(rep), '--reps', str(rep), '--seconds', '60', '--out', str(out / branch / arm),
            '--config', f"experiments/exp1_spe/{config}/{'controller' if arm == 'redirect' else 'control'}.yaml",
            '--script', script, '--h2-streams', '16', '--duplex-rate', '--mqtt-criu-compat', '--h2-max-requests', '100000']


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
    for rep, branch, arm in plan:
        verify_sources(out, hashes)
        admission = out / f'admission_{branch}_{arm}_mqtt_r{rep}'
        admission.mkdir()
        if not wait_until_cool(cpu_package_temperature_sensor(), LIMITS, admission / 'runtime_wait.json'):
            raise RuntimeError('Admission rejected; no retry')
        verify_runtime(admission, profile, 'before_workload')
        monitor = HostMonitor(admission / 'host_samples.csv', temperature_limit_c=LIMITS['max_cpu_package_c'])
        monitor.start()
        command = command_for(out, rep, branch, arm)
        print(f'START {branch}/{arm}/mqtt_r{rep}', flush=True)
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=1300)
        finally:
            monitor.stop.set()
            monitor.join(timeout=5)
        (admission / 'runner.log').write_text(result.stdout + result.stderr)
        write(admission / 'invocation.json', {'argv': command, 'exit_code': result.returncode})
        print(result.stdout + result.stderr, flush=True)
        verify_runtime(admission, profile, 'after_workload')
        if result.returncode or f'mqtt_r{rep}: exit=0' not in result.stdout:
            raise RuntimeError('Runner/harness rejected; raw retained, no retry')
        run = out / branch / arm / f'mqtt_r{rep}'
        for name in ('meta.json', 'a1.pcap', 'controller/events.csv', 'controller/samples.csv', 'allocation.json',
                     'allocation_before_workload.json', 'startup.json', 'cpu_lock.json', 'host_samples.csv', 'lab_stdout.txt'):
            if not (run / name).is_file() or not (run / name).stat().st_size:
                raise RuntimeError(f'Missing artifact: {run / name}')
        verify_sources(out, hashes)
    verify_runtime(out, profile, 'measurement_end')
    apps = {f'{branch}/{arm}/mqtt_r{rep}': application(out / branch / arm / f'mqtt_r{rep}') for rep, branch, arm in plan}
    rows = []
    for rep, branch, arm in plan:
        if arm != 'redirect':
            continue
        red, control = (out / branch / selected / f'mqtt_r{rep}' for selected in ('redirect', 'control'))
        app_ok = all(all(apps[f'{branch}/{selected}/mqtt_r{rep}']['checks'].values()) for selected in ('redirect', 'control'))
        net = network(red, control)
        checks = {**net['checks'], 'application_and_control': app_ok}
        rows.append({'branch': branch, 'rep': rep, 'network': net, 'functional_checks': checks,
                     'functional_ready': all(checks.values()),
                     'candidate_pass': all(checks.values()) and all(net.get('budgets', {'missing': False}).values())})
    write(out / 'application.json', apps)
    write(out / 'metrics.json', rows)
    lines = [f'# MQTT witness {phase} — trial', '', '| Branch | Rep | Functional | Candidate |', '|---|---:|---|---|']
    lines += [f"| {row['branch']} | {row['rep']} | {row['functional_ready']} | {row['candidate_pass']} |" for row in rows]
    lines += ['', 'Queue success is not delivery. Same-connection subscriber witnesses complete payloads; no durable-storage/external-consumer claim.',
              'TCP1883 unchanged, not TLS evidence. No honeydata substitution, no A isolation proof.',
              'All failures retained, no automatic next phase/import. KS descriptive only.']
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    verify_sources(out, hashes)
    verify_runtime(out, profile, 'campaign_end')
    subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=True)
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    if any(state['State']['Running'] or state['State']['OOMKilled'] for state in states):
        raise RuntimeError('Cleanup/OOM audit failed')
    write(out / 'completion_audit.json', {'status': 'WORKFLOW_COMPLETE_REVIEW_REQUIRED', 'trial_runs': len(plan), 'phase': phase,
          'official_N': 0, 'finished_at': time.time()})
    write(out / 'artifact_hashes.json', {str(path.relative_to(out)): digest(path) for path in sorted(out.rglob('*'))
          if path.is_file() and 'source' not in path.relative_to(out).parts and path.name not in ('pipeline.log', 'artifact_hashes.json')})
    print('EXP1_SPE_MQTT_WITNESS_' + phase.upper() + '_COMPLETE', flush=True)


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
