"""Fresh F+OVS screening against contemporaneous B1, 24 trial runs, no retry."""
import argparse
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time

import pandas as pd

from experiments.exp1_spe.baseline_campaign import (
    IMAGES, LIMITS, ROOT, digest, verify_runtime, write,
)
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.host_policy import verify_host_policy
from experiments.exp1_spe.ks import cell_report, handover_done
from experiments.exp1_spe.wire import run_pair as wire_pair
from rcd.netexp.analyze_exp1_tls import analyse
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.run_exp1 import HostMonitor, cpu_package_temperature_sensor

PROTOCOL = json.loads(Path(__file__).with_name('pilot_f_protocol.json').read_text())


def make_plan():
    rng, plan = random.Random(PROTOCOL['seed']), []
    for rep in range(1, PROTOCOL['repetitions_per_cell'] + 1):
        protos = list(PROTOCOL['protocols'])
        rng.shuffle(protos)
        for proto in protos:
            branches = list(PROTOCOL['branches'])
            rng.shuffle(branches)
            for branch in branches:
                arms = list(PROTOCOL['arms'])
                rng.shuffle(arms)
                plan.extend((rep, proto, branch, arm) for arm in arms)
    return plan


def command_for(out, rep, proto, branch, arm):
    config = PROTOCOL[branch]['config_dir']
    return [sys.executable, '-B', '-u', '-m', 'experiments.exp1_spe.run',
            '--protos', proto, '--start-rep', str(rep), '--reps', str(rep),
            '--seconds', str(PROTOCOL['seconds']), '--out', str(out / branch / arm),
            '--config', f"experiments/exp1_spe/{config}/{'controller' if arm == 'redirect' else 'control'}.yaml",
            '--script', PROTOCOL[branch]['script'], '--h2-streams', '16', '--duplex-rate',
            '--mqtt-criu-compat', '--h2-max-requests', '100000']


def candidate_checks(row, wire):
    """Missing measurements fail screening; retain the original outcome either way."""
    checks = {
        'migration_ok': row['migration_ok'], 'session_continues': row['session_continues'],
        'no_rst': row['rst_seen_by_attacker'] == 0,
        'signed_delta_rtt_le_3ms': row.get('d_rtt_ms', float('nan')) <= 3,
        'abs_delta_rtt_le_3ms': abs(row.get('d_rtt_ms', float('nan'))) <= 3,
        'abs_delta_th_le_2pct': abs(row.get('d_th_pct', float('nan'))) <= 2,
        'legacy_retrans_lt_0_2pct': row.get('retrans_pct', float('nan')) < 0.2,
        'overlap_lt_0_2pct': wire.get('retrans_redirect', {}).get('pct', float('nan')) < 0.2,
    }
    if row['proto'] == 'h2':
        segment = wire.get('redirect', {}).get('post')
        checks['modal_segment_matches_control'] = segment is not None and segment == wire.get('control', {}).get('post')
    return {key: bool(value) for key, value in checks.items()}


def verify_sources(out, hashes):
    for name, expected in hashes.items():
        if digest(ROOT / name) != expected or digest(out / 'source' / name) != expected:
            raise RuntimeError(f'Source drift: {name}')


def require_fresh_output(out):
    out = out.resolve()
    if not out.is_relative_to(ROOT / 'results/trial/exp1_spe'):
        raise RuntimeError('Pilot output must be under results/trial/exp1_spe')
    # A supervisor may already have opened pipeline.log in this fresh root.
    if out.exists() and any(p.name != 'pipeline.log' for p in out.iterdir()):
        raise RuntimeError('Fresh root required; no retry/resume')


def main(out):
    require_fresh_output(out)
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.chdir(ROOT)
    os.sched_setaffinity(0, set(range(8, 16)))
    verify_host_policy(out, 'campaign_start')
    verify_cpu_lock(out)
    profile = json.loads((out / 'cpu_lock.json').read_text())
    if profile['cpu_partition'] != 'root' or profile['exclusive_cpus_effective'] != '2-7':
        raise RuntimeError('Exclusive CPU2-7 partition required')
    verify_runtime(out, profile, 'campaign_start')
    images = json.loads(subprocess.check_output(
        ['docker', 'image', 'inspect', 'rcd/controller:dev', 'rcd/lab:dev', 'rcd/ids:dev'], text=True))
    if dict(zip(('/rcd-controller', '/rcd-lab', '/rcd-ids'), (x['Id'] for x in images))) != IMAGES:
        raise RuntimeError('Pinned images differ')
    paths = [ROOT / name for name in ('compose.yaml', 'experiments/compose.locked.yaml',
             'experiments/cpu_lock.py', 'experiments/measurement_limits.json', 'ids/run.sh',
             'scripts/lock_cpus.sh', 'scripts/exp1_cpu_frequency.py',
             'scripts/exp1_kaggle_budget.py', 'scripts/exp1_scheduler_partition.py',
             'experiments/exp1/baseline/snort.rules')]
    for directory in ('experiments/exp1', 'experiments/exp1_spe', 'lab', 'rcd/netexp', 'controller/rcd_controller'):
        paths += [p for p in (ROOT / directory).rglob('*') if p.is_file() and p.suffix in ('.py', '.yaml', '.json')]
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in sorted(set(paths))}
    for name in hashes:
        target = out / 'source' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    plan = make_plan()
    write(out / 'manifest.json', {'classification': 'trial', 'protocol': PROTOCOL, 'plan': plan,
          'source_hashes': hashes, 'images': IMAGES, 'resource_profile': profile,
          'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
          'kernel': os.uname().release, 'python': sys.version, 'started_at': time.time()})
    completed = []
    for rep, proto, branch, arm in plan:
        verify_sources(out, hashes)
        admission = out / f'admission_{branch}_{arm}_{proto}_r{rep}'
        admission.mkdir()
        if not wait_until_cool(cpu_package_temperature_sensor(), LIMITS, admission / 'runtime_wait.json'):
            raise RuntimeError('Admission rejected; no retry')
        verify_runtime(admission, profile, 'before_workload')
        monitor = HostMonitor(admission / 'host_samples.csv', temperature_limit_c=LIMITS['max_cpu_package_c'])
        monitor.start()
        command = command_for(out, rep, proto, branch, arm)
        print(f'START {branch}/{arm}/{proto}_r{rep}', flush=True)
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=1300)
        finally:
            monitor.stop.set()
            monitor.join(timeout=5)
        (admission / 'runner.log').write_text(result.stdout + result.stderr)
        write(admission / 'invocation.json', {'argv': command, 'exit_code': result.returncode})
        print(result.stdout + result.stderr, flush=True)
        verify_runtime(admission, profile, 'after_workload')
        if result.returncode or f'{proto}_r{rep}: exit=0' not in result.stdout:
            raise RuntimeError('Runner/harness rejected; preserve all raw, no retry')
        run = out / branch / arm / f'{proto}_r{rep}'
        for name in ('meta.json', 'a1.pcap', 'controller/events.csv', 'controller/samples.csv',
                     'allocation.json', 'allocation_before_workload.json', 'startup.json',
                     'cpu_lock.json', 'host_samples.csv', 'client.log', 'lab_stdout.txt'):
            if not (run / name).is_file() or not (run / name).stat().st_size:
                raise RuntimeError(f'Missing artifact: {run / name}')
        verify_sources(out, hashes)
        completed.append((rep, proto, branch, arm))
        write(out / 'checkpoint.json', {'completed_runs': completed, 'official_N': 0,
              'note': 'On operational failure current repetition is incomplete; do not import or retry'})
    verify_runtime(out, profile, 'measurement_end')
    rows, wires, ks = [], {}, {}
    for branch in PROTOCOL['branches']:
        for proto in PROTOCOL['protocols']:
            complete = True
            for rep in range(1, PROTOCOL['repetitions_per_cell'] + 1):
                red, control = (out / branch / arm / f'{proto}_r{rep}' for arm in ('redirect', 'control'))
                row = {**analyse(red, control), 'branch': branch, 'rep': rep}
                migration = red / 'migrate.json'
                row['migration_ok'] = json.loads(migration.read_text().splitlines()[0]).get('ok', False) if migration.exists() else False
                done = handover_done(red)
                complete &= done is not None
                wire = wire_pair(red, control, proto) if done is not None else {'verdict': 'N/A', 'reason': 'no handover_done'}
                wires[f'{branch}/{proto}_r{rep}'] = wire
                row['candidate_checks'] = candidate_checks(row, wire)
                row['candidate_pass'] = all(row['candidate_checks'].values())
                rows.append(row)
            ks[f'{branch}/{proto}'] = cell_report(out / branch / 'redirect', out / branch / 'control', proto) if complete else {
                'verdict': 'N/A', 'reason': 'handover failure retained'}
    write(out / 'metrics.json', rows)
    write(out / 'wire.json', wires)
    write(out / 'ks.json', ks)
    lines = ['# F+OVS pilot — trial, fresh N2/cell', '',
             'Screening only. KS descriptive; empirical p N/A. Candidate failures retained.', '',
             '| Branch | Protocol | N | ΔRTT ms mean ± SD | ΔTh % mean ± SD | Candidate checks passed |',
             '|---|---|---:|---:|---:|---:|']
    for branch in PROTOCOL['branches']:
        for proto in PROTOCOL['protocols']:
            group = [row for row in rows if row['branch'] == branch and row['proto'] == proto]
            values = []
            for key in ('d_rtt_ms', 'd_th_pct'):
                series = pd.Series([r.get(key, float('nan')) for r in group]).dropna()
                values.append(f'{series.mean():.4f} ± {series.std(ddof=1):.4f} (n={len(series)})')
            lines.append(f"| {branch} | {proto} | {len(group)} | {values[0]} | {values[1]} | {sum(r['candidate_pass'] for r in group)}/{len(group)} |")
    lines += ['', 'metrics.json retains individual checks, wire.json corrected interval overlap, ks.json descriptive D.',
              'B1 and F use their own matched controls. CRIU and packet continuity do not prove application integrity.',
              'F bundles relay/private switch/CRIU/OVS. Completion marker verifies workflow, not benefit or official promotion.']
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    verify_sources(out, hashes)
    verify_runtime(out, profile, 'campaign_end')
    subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=True)
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    if any(s['State']['Running'] or s['State']['OOMKilled'] for s in states):
        raise RuntimeError('Cleanup or OOM audit failed')
    write(out / 'completion_audit.json', {'status': 'WORKFLOW_COMPLETE_REVIEW_REQUIRED', 'trial_runs': len(completed),
          'official_N': 0, 'method_failures_retained': True, 'finished_at': time.time()})
    write(out / 'artifact_hashes.json', {str(p.relative_to(out)): digest(p) for p in sorted(out.rglob('*'))
          if p.is_file() and 'source' not in p.relative_to(out).parts and p.name not in ('pipeline.log', 'artifact_hashes.json')})
    print('EXP1_SPE_F_PILOT_24_COMPLETE', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--plan-only', action='store_true')
    args = parser.parse_args()
    if args.plan_only:
        print(json.dumps({'protocol': PROTOCOL, 'plan': make_plan()}, indent=2))
    else:
        require_fresh_output(args.out)  # reject old/official evidence before writing a failure receipt
        try:
            main(args.out)
        except BaseException as exc:
            if args.out.exists():
                write(args.out / 'failure.json', {'error': repr(exc), 'recorded_at': time.time(),
                      'official_N': 0, 'auto_retry': False, 'disposition': 'raw retained; current repetition not admitted'})
            subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=False)
            raise
