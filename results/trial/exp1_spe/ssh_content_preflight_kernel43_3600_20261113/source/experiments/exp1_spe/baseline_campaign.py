"""Fresh B1 baseline: 20 matched pairs per protocol, KS descriptive, no retry."""
import argparse
import ast
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.host_policy import verify_host_policy
from experiments.exp1.run import verify_resource_profile
from experiments.exp1_spe.ks import cell_report, handover_done
from experiments.exp1_spe.wire import run_pair as wire_pair
from rcd.netexp.analyze_exp1_tls import analyse
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.run_exp1 import HostMonitor, cpu_package_temperature_sensor

OUT = None
CURRENT_REP = None
PROTOCOL = json.loads(Path(__file__).with_name("baseline_protocol.json").read_text())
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


def make_plan(first_rep=1):
    rng = random.Random(PROTOCOL['seed'])
    plan = []
    for rep in range(1, PROTOCOL['repetitions_per_cell'] + 1):
        protos = list(PROTOCOL['protocols'])
        rng.shuffle(protos)
        for proto in protos:
            arms = list(PROTOCOL['arms'])
            rng.shuffle(arms)
            plan.extend((rep, proto, arm) for arm in arms)
    return [task for task in plan if task[0] >= first_rep]


def verify_parent_sources(parent, current):
    previous = json.loads((parent / 'manifest.json').read_text())['source_hashes']
    if previous.keys() != current.keys():
        raise RuntimeError('Continuation source inventory differs')
    scheduler = {'experiments/exp1_spe/baseline_campaign.py', 'experiments/exp1_spe/run.py'}
    for name, expected in previous.items():
        if digest(parent / 'source' / name) != expected:
            raise RuntimeError(f'Parent source snapshot changed: {name}')
        if name not in scheduler and current[name] != expected:
            raise RuntimeError(f'Measurement source changed: {name}')
    worker = 'experiments/exp1_spe/run.py'
    old = (parent / 'source' / worker).read_text()
    expected = old.replace('    ap.add_argument("--reps", type=int, default=1)\n',
        '    ap.add_argument("--reps", type=int, default=1)\n'
        '    ap.add_argument("--start-rep", type=int, default=1, help="first repetition to run; earlier reps are not generated")\n')
    expected = expected.replace('    a = ap.parse_args()\n',
        '    a = ap.parse_args()\n    if not 1 <= a.start_rep <= a.reps:\n'
        '        ap.error("require 1 <= --start-rep <= --reps")\n')
    expected = expected.replace('range(1, a.reps + 1)', 'range(a.start_rep, a.reps + 1)')
    if (ROOT / worker).read_text() != expected:
        raise RuntimeError('Worker differs beyond repetition scheduling')
    campaign = 'experiments/exp1_spe/baseline_campaign.py'
    trees = [ast.parse(path.read_text()) for path in (parent / 'source' / campaign, ROOT / campaign)]
    for name in ('digest', 'verify_runtime', 'quarantine_block'):
        definitions = [next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name) for tree in trees]
        if ast.dump(definitions[0]) != ast.dump(definitions[1]):
            raise RuntimeError(f'Continuation changed guard/helper: {name}')


def verify_parent_raw(parent):
    checkpoint = json.loads((parent / 'pause_checkpoint.json').read_text())
    audit = json.loads((parent / checkpoint['raw_audit']).read_text())
    if audit['status'] != 'PASS' or checkpoint['retained_runs'] != 102 or checkpoint['next_rep'] != 18:
        raise RuntimeError('Expected audited 17-block / 102-run prefix')
    for filename in ('pause_checkpoint_hashes.json', checkpoint['raw_hashes']):
        for name, expected in json.loads((parent / filename).read_text()).items():
            if digest(parent / name) != expected:
                raise RuntimeError(f'Parent checkpoint/raw changed: {name}')
    for rep, proto, arm in make_plan():
        if rep < checkpoint['next_rep']:
            if not (parent / arm / f'{proto}_r{rep}' / 'meta.json').is_file():
                raise RuntimeError('Parent prefix missing planned run')
    return checkpoint


def verify_continuation_profile(previous, current, allow_reboot=False):
    rebooted = previous['boot_id'] != current['boot_id']
    if rebooted and not allow_reboot:
        raise RuntimeError('Continuation incompatible: boot_id; explicit --allow-reboot required')
    old_profile, new_profile = (dict(x['resource_profile']) for x in (previous, current))
    if rebooted:
        old_irq, new_irq = (x.pop('irq_affinity') for x in (old_profile, new_profile))
        if Counter(old_irq.values()) != Counter(new_irq.values()):
            raise RuntimeError('Continuation incompatible: IRQ affinity distribution')
    if old_profile != new_profile:
        raise RuntimeError('Continuation incompatible: resource_profile')
    for field in ('protocol', 'images', 'kernel', 'python', 'measurement_limits'):
        if previous[field] != current[field]:
            raise RuntimeError(f'Continuation incompatible: {field}')


def quarantine_block(out, rep):
    destination = ROOT / 'results/trial/exp1_spe/runtime_exclusions' / out.name / f'block{rep:02d}'
    destination.mkdir(parents=True, exist_ok=False)
    moved = []
    for proto in PROTOCOL['protocols']:
        for arm in PROTOCOL['arms']:
            for source in (out / arm / f'{proto}_r{rep}', out / f'admission_{arm}_{proto}_r{rep}'):
                if source.exists():
                    relative = source.relative_to(out)
                    target = destination / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(source), target)
                    moved.append(str(relative))
    write(destination / 'exclusion.json', {'root': str(out), 'rep': rep, 'paths': moved,
          'reason': 'operational/harness rejection; entire matched block excluded, no outcome filtering',
          'included_in_official_N': False, 'auto_retry': False})


def main(out, parent=None, allow_reboot=False):
    global OUT, CURRENT_REP
    OUT = out.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    os.chdir(ROOT)
    os.sched_setaffinity(0, set(range(8, 16)))
    if (OUT / 'manifest.json').exists() or (OUT / 'redirect').exists() or (OUT / 'control').exists():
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
    first_rep, retained = 1, 0
    if parent is not None:
        parent = parent.resolve()
        previous = json.loads((parent / 'manifest.json').read_text())
        verify_parent_sources(parent, hashes)
        checkpoint = verify_parent_raw(parent)
        current = {'protocol': PROTOCOL, 'resource_profile': profile, 'images': IMAGES,
                'kernel': os.uname().release, 'python': sys.version,
                'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
                'measurement_limits': LIMITS}
        verify_continuation_profile(previous, current, allow_reboot)
        write(OUT / 'resume_compatibility.json', {'status': 'PASS', 'allow_reboot': allow_reboot,
              'previous': {key: previous[key] for key in current}, 'current': current,
              'IRQ_rule': 'same affinity distribution across reboot; exact full profile within boot',
              'limitation': 'Old IRQ device identity unavailable; owner accepted affinity distribution comparison'})
        if previous['plan'] != [list(task) for task in make_plan()]:
            raise RuntimeError('Continuation changes the frozen task order')
        first_rep, retained = checkpoint['next_rep'], checkpoint['retained_runs']
    plan = make_plan(first_rep)
    if len(plan) != 120 - retained or len(set(plan)) != len(plan):
        raise RuntimeError('Frozen plan/retained prefix count differs')
    write(OUT / 'manifest.json', {'classification': 'official_baseline_b1', 'reps_per_cell': 20,
          'planned_runs': len(plan), 'target_combined_runs': 120, 'retained_official_runs': retained,
          'first_rep': first_rep, 'last_rep': 20, 'parent': str(parent) if parent else None,
          'allow_reboot': allow_reboot,
          'protocol': PROTOCOL, 'seed': 20261112, 'plan': plan, 'seconds': 60,
          'h2_streams': 16, 'duplex_rate': True, 'mqtt_criu_compat': True,
          'h2_max_requests': 100000, 'method': 'B1 direct redirect + CRIU in netns',
          'ks': 'Descriptive only; never an acceptance gate; sampling/calibration in ks_protocol.json',
          'retry': False, 'imported_runs': 0, 'measurement_limits': LIMITS,
          'resource_profile': profile, 'images': IMAGES, 'source_hashes': hashes,
          'kernel': os.uname().release, 'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
          'python': sys.version, 'started_at': time.time()})
    for rep, proto, arm in plan:
        CURRENT_REP = rep
        verify_sources(hashes)
        run = OUT / arm / f'{proto}_r{rep}'
        admission = OUT / f'admission_{arm}_{proto}_r{rep}'
        admission.mkdir()
        if not wait_until_cool(cpu_package_temperature_sensor(), LIMITS, admission / 'runtime_wait.json'):
            raise RuntimeError('Admission guard rejected; no retry')
        verify_runtime(admission, profile, 'before_workload')
        monitor = HostMonitor(admission / 'host_samples.csv', temperature_limit_c=LIMITS['max_cpu_package_c'])
        monitor.start()
        config = f"experiments/exp1_spe/baseline/{'controller' if arm == 'redirect' else 'control'}.yaml"
        command = [sys.executable, '-B', '-u', '-m', 'experiments.exp1_spe.run',
                   '--protos', proto, '--start-rep', str(rep), '--reps', str(rep), '--seconds', '60', '--out', str(OUT / arm),
                   '--config', config, '--h2-streams', '16', '--duplex-rate',
                   '--mqtt-criu-compat', '--h2-max-requests', '100000']
        print(f'START {arm}/{proto}_r{rep}', flush=True)
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=1300)
        finally:
            monitor.stop.set()
            monitor.join(timeout=5)
        (admission / 'runner.log').write_text(result.stdout + result.stderr)
        print(result.stdout + result.stderr, flush=True)
        write(admission / 'invocation.json', {'argv': command, 'exit_code': result.returncode})
        verify_runtime(admission, profile, 'after_workload')
        if result.returncode or f'{proto}_r{rep}: exit=0' not in result.stdout:
            raise RuntimeError(f'Runner/workload failed; preserve {run}')
        for name in ('meta.json', 'a1.pcap', 'controller/events.csv', 'controller/samples.csv',
                     'allocation.json', 'allocation_before_workload.json', 'startup.json',
                     'cpu_lock.json', 'host_samples.csv', 'client.log', 'lab_stdout.txt'):
            if not (run / name).is_file() or not (run / name).stat().st_size:
                raise RuntimeError(f'Missing artifact: {run / name}')
        verify_sources(hashes)
    verify_runtime(OUT, profile, 'measurement_end')
    rows, ks, wire = [], {}, {}
    CURRENT_REP = None
    view = OUT
    if parent is not None:
        verify_parent_raw(parent)
        view = OUT / 'combined'
        mapping = {}
        for rep, proto, arm in make_plan():
            source = (parent if rep < first_rep else OUT) / arm / f'{proto}_r{rep}'
            link = view / arm / source.name
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(source, target_is_directory=True)
            mapping[str(link.relative_to(OUT))] = str(source)
        write(OUT / 'combined_run_map.json', mapping)
    for proto in PROTOCOL['protocols']:
        primary_complete = True
        for rep in range(1, 21):
            red, control = view / 'redirect' / f'{proto}_r{rep}', view / 'control' / f'{proto}_r{rep}'
            row = analyse(red, control)
            migrate = red / 'migrate.json'
            row['migration_ok'] = json.loads(migrate.read_text().splitlines()[0]).get('ok', False) if migrate.exists() else False
            rows.append(row)
            if handover_done(red) is None:
                primary_complete = False
                wire[f'{proto}_r{rep}'] = {'verdict': 'N/A', 'reason': 'no handover_done; outcome retained'}
            else:
                wire[f'{proto}_r{rep}'] = wire_pair(red, control, proto)
        ks[proto] = cell_report(view / 'redirect', view / 'control', proto) if primary_complete else {
            'verdict': 'N/A', 'reason': 'at least one missing handover_done; no silent removal of failed runs'}
    write(OUT / 'metrics.json', rows)
    write(OUT / 'ks.json', ks)
    write(OUT / 'wire.json', wire)
    subprocess.run([sys.executable, '-B', '-m', 'rcd.netexp.analyze_exp1_tls',
                    '--root', str(view / 'redirect'), '--ctrl', str(view / 'control')], check=True)
    lines = ['# B1 baseline — fresh20/cell', '',
             '60 baseline + 60 matched controls; B1 CRIU reconstruction. KS descriptive only.', '',
             '| Proto | N | Migration/session/RST failures | Mean ± sample SD ΔRTT ms | Mean ± sample SD ΔTh % |',
             '|---|---:|---|---:|---:|']
    for proto in PROTOCOL['protocols']:
        group = pd.DataFrame([r for r in rows if r['proto'] == proto])
        values = []
        for key in ('d_rtt_ms', 'd_th_pct'):
            series = pd.to_numeric(group.get(key, pd.Series(dtype=float)), errors='coerce').dropna()
            values.append(f'{series.mean():.4f} ± {series.std(ddof=1):.4f} (n={len(series)})')
        failures = f"{int((~group.migration_ok).sum())}/{int((~group.session_continues).sum())}/{int((group.rst_seen_by_attacker > 0).sum())}"
        lines.append(f"| {proto} | {len(group)} | {failures} | {values[0]} | {values[1]} |")
    lines += ['', 'Raw: metrics.json, wire.json (corrected byte overlap), ks.json, redirect/rounds.csv and aggregate.csv.',
              'Retransmission at attacker tap does not include packets lost before capture. N/A is never zero/pass.',
              'No trial imports, no performance/KS based rejection, no MSS/MTU/shaper changes. Completion requires independent raw audit.']
    (OUT / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    verify_sources(hashes)
    if parent is not None:
        verify_parent_sources(parent, hashes)
        verify_parent_raw(parent)
    verify_runtime(OUT, profile, 'campaign_end')
    subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=True)
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    if any(s['State']['Running'] or s['State']['OOMKilled'] for s in states):
        raise RuntimeError('Cleanup or OOM audit failed')
    write(OUT / 'completion_audit.json', {'status': 'PASS', 'official_runs': 120, 'primary_runs': 60, 'controls': 60,
          'new_runs': len(plan), 'retained_runs': retained, 'analysis_view': str(view),
          'method_outcomes_retained': True, 'source_files': len(hashes),
          'containers_stopped': True, 'oom': False, 'finished_at': time.time()})
    write(OUT / 'artifact_hashes.json', {str(p.relative_to(OUT)): digest(p)
          for p in sorted(OUT.rglob('*')) if p.is_file() and 'source' not in p.relative_to(OUT).parts
          and p.name not in ('pipeline.log', 'artifact_hashes.json', 'README.md')})
    print('EXP1_SPE_BASELINE_RESUME18_COMBINED120_COMPLETE' if parent else 'EXP1_SPE_BASELINE_120_COMPLETE', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--continue-from', type=Path, help='new root after the audited 17-block prefix')
    parser.add_argument('--allow-reboot', action='store_true', help='allow a new boot with unchanged profile and IRQ affinity distribution')
    args = parser.parse_args()
    if args.allow_reboot and not args.continue_from:
        parser.error('--allow-reboot requires --continue-from')
    try:
        main(args.out, args.continue_from, args.allow_reboot)
    except BaseException as exc:
        if OUT is not None:
            write(OUT / 'failure.json', {'error': repr(exc), 'recorded_at': time.time(), 'auto_retry': False})
        subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=False)
        if OUT is not None and CURRENT_REP is not None:
            quarantine_block(OUT, CURRENT_REP)
        raise
