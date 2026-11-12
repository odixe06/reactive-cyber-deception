"""H2 B1/control diagnostic pair; unchanged method, socket observer in both arms."""
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.host_policy import verify_host_policy
from experiments.exp1.run import verify_resource_profile
from experiments.exp1_spe.ks import cell_report, handover_done, run_pair as ks_pair
from experiments.exp1_spe.wire import run_pair as wire_pair
from rcd.netexp.analyze_exp1_tls import analyse
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.run_exp1 import HostMonitor, cpu_package_temperature_sensor

OUT = Path(__file__).resolve().parent
LIMITS = json.loads((ROOT / 'experiments/measurement_limits.json').read_text())
IMAGES = json.loads((ROOT / 'experiments/exp1/image_manifest.json').read_text())['images']


def write(path, value):
    path.write_text(json.dumps(value, indent=2, default=lambda x: x.item()) + '\n')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as fh:
        for block in iter(lambda: fh.read(2**20), b''):
            h.update(block)
    return h.hexdigest()


def verify_sources(hashes):
    for name, expected in hashes.items():
        if digest(ROOT / name) != expected or digest(OUT / 'source' / name) != expected:
            raise RuntimeError(f'Source drift: {name}')


def verify_runtime(folder, profile, phase):
    verify_host_policy(folder, phase)
    verify_cpu_lock(folder)
    verify_resource_profile(folder, profile, phase)
    if (folder / 'environment_invalid.json').exists():
        raise RuntimeError(f'Operational guard rejected {folder}')


def main():
    os.chdir(ROOT)
    os.sched_setaffinity(0, set(range(8, 16)))
    if (OUT / 'manifest.json').exists():
        raise RuntimeError('Fresh root required; no retry or resume')
    verify_host_policy(OUT, 'campaign_start')
    verify_cpu_lock(OUT)
    profile = json.loads((OUT / 'cpu_lock.json').read_text())
    if profile['cpu_partition'] != 'root' or profile['exclusive_cpus_effective'] != '2-7':
        raise RuntimeError('Exclusive CPU2-7 partition required')
    verify_resource_profile(OUT, profile)
    images = json.loads(subprocess.check_output(
        ['docker', 'image', 'inspect', 'rcd/controller:dev', 'rcd/lab:dev', 'rcd/ids:dev'], text=True))
    if dict(zip(('/rcd-controller', '/rcd-lab', '/rcd-ids'), (x['Id'] for x in images))) != IMAGES:
        raise RuntimeError('Pinned images differ')
    paths = [Path(__file__), ROOT / 'compose.yaml', ROOT / 'experiments/compose.locked.yaml',
             ROOT / 'experiments/cpu_lock.py', ROOT / 'experiments/measurement_limits.json',
             ROOT / 'scripts/lock_cpus.sh', ROOT / 'scripts/exp1_kaggle_budget.py',
             ROOT / 'scripts/exp1_scheduler_partition.py', ROOT / 'scripts/exp1_cpu_frequency.py',
             ROOT / 'ids/run.sh', ROOT / 'experiments/exp1/baseline/snort.rules',
             ROOT / 'experiments/exp1/compose.common.yaml', ROOT / 'experiments/exp1/image_manifest.json',
             ROOT / 'experiments/exp1/resources.py', ROOT / 'experiments/exp1/run.py',
             ROOT / 'experiments/exp1/host_policy.py', ROOT / 'experiments/exp1/host_policy.json']
    for directory in ('experiments/exp1_spe', 'lab', 'rcd/netexp', 'controller/rcd_controller'):
        paths += [p for p in (ROOT / directory).rglob('*')
                  if p.is_file() and p.suffix in ('.py', '.yaml', '.json')]
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in sorted(set(paths))}
    for name in hashes:
        target = OUT / 'source' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    rng = random.Random(20261112)
    protos = ['h2']
    rng.shuffle(protos)
    plan = []
    for proto in protos:
        arms = ['redirect', 'control']
        rng.shuffle(arms)
        plan += [(proto, arm) for arm in arms]
    write(OUT / 'manifest.json', {'classification': 'trial', 'reps_per_cell': 1,
          'planned_runs': 2, 'seed': 20261112, 'plan': plan, 'seconds': 60,
          'h2_streams': 16, 'duplex_rate': True, 'mqtt_criu_compat': True,
          'h2_max_requests': 100000, 'method': 'B1 direct redirect + CRIU in netns',
          'ks': 'Descriptive only; no acceptance gate; empirical p N/A below 6 controls per cell',
          'retry': False, 'imported_runs': 0, 'measurement_limits': LIMITS,
          'resource_profile': profile, 'images': IMAGES, 'source_hashes': hashes,
          'kernel': os.uname().release, 'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
          'python': sys.version, 'started_at': time.time()})
    for proto, arm in plan:
        verify_sources(hashes)
        run = OUT / arm / f'{proto}_r1'
        admission = OUT / f'admission_{arm}_{proto}'
        admission.mkdir()
        if not wait_until_cool(cpu_package_temperature_sensor(), LIMITS, admission / 'runtime_wait.json'):
            raise RuntimeError('Admission guard rejected; no retry')
        verify_runtime(admission, profile, 'before_workload')
        monitor = HostMonitor(admission / 'host_samples.csv', temperature_limit_c=LIMITS['max_cpu_package_c'])
        monitor.start()
        config = f"experiments/exp1_spe/baseline/{'controller' if arm == 'redirect' else 'control'}.yaml"
        command = [sys.executable, '-B', '-u', '-m', 'experiments.exp1_spe.run',
                   '--protos', proto, '--reps', '1', '--seconds', '60', '--out', str(OUT / arm),
                   '--config', config, '--h2-streams', '16', '--duplex-rate',
                   '--mqtt-criu-compat', '--h2-max-requests', '100000',
                   '--script', 'exp1_spe_tcp_diagnostic.py']
        print(f'START {arm}/{proto}_r1', flush=True)
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=1300)
        finally:
            monitor.stop.set()
            monitor.join(timeout=5)
        (admission / 'runner.log').write_text(result.stdout + result.stderr)
        print(result.stdout + result.stderr, flush=True)
        write(admission / 'invocation.json', {'argv': command, 'exit_code': result.returncode})
        verify_runtime(admission, profile, 'after_workload')
        if result.returncode or f'{proto}_r1: exit=0' not in result.stdout:
            raise RuntimeError(f'Runner/workload failed; preserve {run}')
        for name in ('meta.json', 'a1.pcap', 'controller/events.csv', 'controller/samples.csv',
                     'allocation.json', 'allocation_before_workload.json', 'startup.json',
                     'cpu_lock.json', 'host_samples.csv', 'client.log', 'lab_stdout.txt',
                     'socket_samples.jsonl', 'tcp_before.json', 'tcp_after.json'):
            if not (run / name).is_file() or not (run / name).stat().st_size:
                raise RuntimeError(f'Missing artifact: {run / name}')
        samples = [json.loads(line) for line in (run / 'socket_samples.jsonl').read_text().splitlines()]
        meta = json.loads((run / 'meta.json').read_text())
        if (len(samples) < 2 or samples[0]['t'] > meta['t_start'] + 1
                or samples[-1]['t'] < meta['t_start'] + meta['seconds'] - 5
                or any(item['exit_code'] for row in samples for item in row['sockets'].values())):
            raise RuntimeError(f'Incomplete socket observer: {run}')
        verify_sources(hashes)
    rows, ks, wire = [], {}, {}
    for proto in ('h2',):
        red, control = OUT / 'redirect' / f'{proto}_r1', OUT / 'control' / f'{proto}_r1'
        rows.append(analyse(red, control))
        if handover_done(red) is not None:
            ks[proto] = {**cell_report(OUT / 'redirect', OUT / 'control', proto),
                         'pair': ks_pair(red, control, proto)}
            wire[proto] = wire_pair(red, control, proto)
        else:
            ks[proto] = {'verdict': 'N/A', 'reason': 'no handover_done; method outcome retained'}
            wire[proto] = {'verdict': 'N/A', 'reason': 'no handover_done'}
    write(OUT / 'metrics.json', rows)
    write(OUT / 'ks.json', ks)
    write(OUT / 'wire.json', wire)
    subprocess.run([sys.executable, '-B', '-m', 'rcd.netexp.analyze_exp1_tls',
                    '--root', str(OUT / 'redirect'), '--ctrl', str(OUT / 'control')], check=True)
    verify_sources(hashes)
    verify_runtime(OUT, profile, 'campaign_end')
    subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=True)
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    if any(s['State']['Running'] or s['State']['OOMKilled'] for s in states):
        raise RuntimeError('Cleanup or OOM audit failed')
    write(OUT / 'completion_audit.json', {'status': 'PASS', 'trial_runs': 2,
          'method_outcomes_retained': True, 'source_files': len(hashes),
          'containers_stopped': True, 'oom': False, 'finished_at': time.time()})
    write(OUT / 'artifact_hashes.json', {str(p.relative_to(OUT)): digest(p)
          for p in sorted(OUT.rglob('*')) if p.is_file() and 'source' not in p.relative_to(OUT).parts
          and p.name not in ('pipeline.log', 'artifact_hashes.json', 'README.md')})
    print('EXP1_SPE_BASELINE_DIAGNOSTIC_2_COMPLETE', flush=True)


if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        write(OUT / 'failure.json', {'error': repr(exc), 'recorded_at': time.time(), 'auto_retry': False})
        subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=False)
        raise
