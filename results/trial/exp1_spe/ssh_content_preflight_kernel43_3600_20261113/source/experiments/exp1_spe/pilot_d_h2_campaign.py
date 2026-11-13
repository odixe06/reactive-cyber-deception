"""H2 application/D pilot with common client for B1, F and F+D, twelve fresh trial runs."""
import argparse
import importlib.metadata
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
from experiments.exp1_spe.ks import cell_report, handover_done
from experiments.exp1_spe.pilot_f_campaign import candidate_checks, require_fresh_output, verify_sources
from experiments.exp1_spe.wire import run_pair as wire_pair
from rcd.netexp.analyze_exp1_tls import analyse
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.run_exp1 import HostMonitor, cpu_package_temperature_sensor

PROTOCOL = json.loads(Path(__file__).with_name('pilot_d_h2_protocol.json').read_text())


def make_plan():
    rng, plan = random.Random(PROTOCOL['seed']), []
    for rep in range(1, PROTOCOL['repetitions_per_cell'] + 1):
        branches = list(PROTOCOL['branches'])
        rng.shuffle(branches)
        for branch in branches:
            arms = list(PROTOCOL['arms'])
            rng.shuffle(arms)
            plan.extend((rep, branch, arm) for arm in arms)
    return plan


def command_for(out, rep, branch, arm):
    config = 'baseline' if branch == 'b1' else 'trial/proxy_fast'
    script = 'exp1_spe_content_b1.py' if branch == 'b1' else 'exp1_spe_content.py'
    command = [sys.executable, '-B', '-u', '-m', 'experiments.exp1_spe.run', '--protos', 'h2',
               '--start-rep', str(rep), '--reps', str(rep), '--seconds', '60', '--out', str(out / branch / arm),
               '--config', f"experiments/exp1_spe/{config}/{'controller' if arm == 'redirect' else 'control'}.yaml",
               '--script', script, '--h2-streams', '16', '--duplex-rate', '--mqtt-criu-compat',
               '--h2-max-requests', '100000']
    return command + (['--honey-blob'] if branch == 'f_d' else [])


def ledger_checks(report):
    return {'nonempty': report['attempted'] > 0, 'complete_ids': all(report[key] == 0 for key in (
            'missing_terminal', 'unexpected_terminal', 'duplicate_attempts', 'duplicate_terminal', 'request_time_mismatches')),
            'ids_increase': report['request_ids_increasing'], 'no_app_failure': report['failed'] == 0,
            'correct_sizes': report['successful_sizes'] == [262144]}


def main(out):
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
    write(out / 'manifest.json', {'classification': 'trial_application_suite', 'protocol': PROTOCOL, 'plan': plan,
          'source_hashes': hashes, 'resource_profile': profile, 'images': IMAGES,
          'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(), 'kernel': os.uname().release,
          'python': sys.version, 'packages': {name: importlib.metadata.version(name) for name in ('numpy', 'pandas', 'scipy', 'h2')},
          'started_at': time.time(), 'baseline_imports': 0})
    completed = []
    for rep, branch, arm in plan:
        verify_sources(out, hashes)
        admission = out / f'admission_{branch}_{arm}_h2_r{rep}'
        admission.mkdir()
        if not wait_until_cool(cpu_package_temperature_sensor(), LIMITS, admission / 'runtime_wait.json'):
            raise RuntimeError('Admission rejected; no retry')
        verify_runtime(admission, profile, 'before_workload')
        monitor = HostMonitor(admission / 'host_samples.csv', temperature_limit_c=LIMITS['max_cpu_package_c'])
        monitor.start()
        command = command_for(out, rep, branch, arm)
        print(f'START {branch}/{arm}/h2_r{rep}', flush=True)
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=1300)
        finally:
            monitor.stop.set()
            monitor.join(timeout=5)
        (admission / 'runner.log').write_text(result.stdout + result.stderr)
        write(admission / 'invocation.json', {'argv': command, 'exit_code': result.returncode})
        print(result.stdout + result.stderr, flush=True)
        verify_runtime(admission, profile, 'after_workload')
        if result.returncode or f'h2_r{rep}: exit=0' not in result.stdout:
            raise RuntimeError('Runner/harness rejected; preserve all raw, no retry')
        run = out / branch / arm / f'h2_r{rep}'
        for name in ('meta.json', 'a1.pcap', 'controller/events.csv', 'controller/samples.csv',
                     'allocation.json', 'allocation_before_workload.json', 'startup.json', 'cpu_lock.json',
                     'host_samples.csv', 'lab_stdout.txt'):
            if not (run / name).is_file() or not (run / name).stat().st_size:
                raise RuntimeError(f'Missing artifact: {run / name}')
        if not (run / 'client.log').is_file():
            raise RuntimeError('Missing client log; an empty successful-client log is allowed')
        verify_sources(out, hashes)
        completed.append((rep, branch, arm))
        write(out / 'checkpoint.json', {'completed_runs': completed, 'official_N': 0})
    verify_runtime(out, profile, 'measurement_end')
    rows, wire, apps, ks = [], {}, {}, {}
    for branch in PROTOCOL['branches']:
        for rep in range(1, PROTOCOL['repetitions_per_cell'] + 1):
            red, control = (out / branch / arm / f'h2_r{rep}' for arm in ('redirect', 'control'))
            row = {**analyse(red, control), 'branch': branch, 'rep': rep}
            migration = red / 'migrate.json'
            row['migration_ok'] = json.loads(migration.read_text().splitlines()[0]).get('ok', False) if migration.exists() else False
            done = handover_done(red)
            traits = wire_pair(red, control, 'h2') if done is not None else {'verdict': 'N/A', 'reason': 'no handover_done'}
            wire[f'{branch}/h2_r{rep}'] = traits
            row['transport_checks'] = candidate_checks(row, traits)
            for arm, run in (('redirect', red), ('control', control)):
                key = f'{branch}/{arm}/h2_r{rep}'
                if all((run / name).is_file() for name in ('content.csv', 'content.requests.csv', 'content_hashes.json')):
                    apps[key] = application_report(run)
                    apps[key]['ledger_checks'] = ledger_checks(apps[key])
                else:
                    apps[key] = {'verdict': 'N/A', 'reason': 'application output missing; method failure retained', 'ledger_checks': {'output_present': False}}
            rows.append(row)
        ks[branch] = cell_report(out / branch / 'redirect', out / branch / 'control', 'h2') if all(
            handover_done(out / branch / 'redirect' / f'h2_r{rep}') is not None for rep in (1, 2)) else {'verdict': 'N/A', 'reason': 'handover failure retained'}
    f_times = [row['migrate_s'] for row in rows if row['branch'] == 'f' and row.get('migrate_s') is not None]
    for row in rows:
        report = apps[f"{row['branch']}/redirect/h2_r{row['rep']}"]
        row['application_checks'] = report['ledger_checks']
        if row['branch'] == 'f_d':
            after = report.get('phases', {}).get('after', {})
            wall = row.get('migrate_s')
            row['D_checks'] = {
                'real_before_cut': report.get('phases', {}).get('before', {}).get('real', 0) > 0,
                'honey_after_cut': after.get('honey', 0) > 0,
                'no_postcut_leak_or_failure': all(after.get(key, -1) == 0 for key in ('real', 'other', 'failed')),
                'noD_positive_controls': all(all(apps[f'{branch}/redirect/h2_r{rep}']['ledger_checks'].values()) and
                                            apps[f'{branch}/redirect/h2_r{rep}'].get('phases', {}).get('after', {}).get('real', 0) > 0
                                            for branch in ('b1', 'f') for rep in (1, 2)),
                'all_controls_real_and_complete': all(all(value['ledger_checks'].values()) and
                    value.get('phases', {}).get('uncut', {}).get('real', 0) == value.get('terminal', -1)
                    for key, value in apps.items() if '/control/' in key),
                'agent_wall_overhead_le_10ms': bool(f_times) and wall is not None and wall <= statistics.median(f_times) + 0.010,
            }
            row['D_candidate_pass'] = all(row['transport_checks'].values()) and all(row['application_checks'].values()) and all(row['D_checks'].values())
    write(out / 'metrics.json', rows)
    write(out / 'wire.json', wire)
    write(out / 'application.json', apps)
    write(out / 'ks.json', ks)
    lines = ['# D H2 application pilot — fresh N2/cell, trial', '',
             'Same content client for B1/F/F+D and all controls; no imports into B1/120.', '',
             '| Branch | Rep | ΔRTT ms | ΔTh % | Ledger pass | D candidate |', '|---|---:|---:|---:|---|---|']
    for row in rows:
        lines.append(f"| {row['branch']} | {row['rep']} | {row.get('d_rtt_ms', float('nan')):.4f} | {row.get('d_th_pct', float('nan')):.4f} | {all(row['application_checks'].values())} | {row.get('D_candidate_pass', 'N/A')} |")
    lines += ['', 'application.json reconciles all attempts, pending/failure/duplicate IDs, and before/inflight/after cut.',
              'In-flight mixed responses retained. KS descriptive/N2 empirical p N/A. Random-byte honey is not semantic credibility.',
              'Completion is workflow only; raw audit and module review required. SSH/MQTT are subsequent suite stages.']
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    verify_sources(out, hashes)
    verify_runtime(out, profile, 'campaign_end')
    subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=True)
    states = json.loads(subprocess.check_output(['docker', 'inspect', 'rcd-controller', 'rcd-ids', 'rcd-lab'], text=True))
    if any(s['State']['Running'] or s['State']['OOMKilled'] for s in states):
        raise RuntimeError('Cleanup or OOM audit failed')
    write(out / 'completion_audit.json', {'status': 'WORKFLOW_COMPLETE_REVIEW_REQUIRED', 'trial_runs': len(completed),
          'official_N': 0, 'finished_at': time.time()})
    write(out / 'artifact_hashes.json', {str(p.relative_to(out)): digest(p) for p in sorted(out.rglob('*'))
          if p.is_file() and 'source' not in p.relative_to(out).parts and p.name not in ('pipeline.log', 'artifact_hashes.json')})
    print('EXP1_SPE_D_H2_PILOT_12_COMPLETE', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--plan-only', action='store_true')
    args = parser.parse_args()
    if args.plan_only:
        print(json.dumps({'protocol': PROTOCOL, 'plan': make_plan()}, indent=2))
    else:
        require_fresh_output(args.out)
        try:
            main(args.out)
        except BaseException as exc:
            if args.out.exists():
                write(args.out / 'failure.json', {'error': repr(exc), 'recorded_at': time.time(),
                      'official_N': 0, 'auto_retry': False, 'disposition': 'raw retained; current repetition not admitted'})
            subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], check=False)
            raise
