"""Sequential operational guard comparison; never imports samples into official N."""
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from experiments.exp1.run import locked_startup
from experiments.exp1.resources import verify_allocation
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.study import environment
from rcd.netexp.run_exp1 import run_one, cpu_package_temperature_sensor
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.analyze_exp1_integrity import audit_run, run_metrics


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def profile():
    paths = {
        'platform_profile': Path('/sys/firmware/acpi/platform_profile'),
        'no_turbo': Path('/sys/devices/system/cpu/intel_pstate/no_turbo'),
        'ac_online': Path('/sys/class/power_supply/ACAD/online'),
    }
    for cpu in range(16):
        for field in ('scaling_governor', 'energy_performance_preference',
                      'scaling_min_freq', 'scaling_max_freq', 'related_cpus'):
            paths[f'cpu{cpu}/{field}'] = Path(f'/sys/devices/system/cpu/cpu{cpu}/cpufreq/{field}')
    return {key: path.read_text().strip() for key, path in paths.items()}


def main():
    os.chdir(ROOT)
    assert not (OUT / 'protocol.json').exists(), 'Use a new trial root; do not overwrite attempts'
    limits_path = ROOT / 'experiments/measurement_limits.json'
    limits_text = limits_path.read_text()
    limits = json.loads(limits_text)
    baseline = ROOT / 'results/official/exp1/paper_baseline_locked_20261106/manifest.json'
    hashes = json.loads(baseline.read_text())['source_hashes']
    images = json.loads((ROOT / 'experiments/exp1/image_manifest.json').read_text())['images']
    command = ['ryu-manager', '--default-log-level', '30', '--ofp-tcp-listen-port', '6653',
               'rcd_controller.author_baseline']
    initial = profile()
    assert initial['platform_profile'] == 'performance' and initial['ac_online'] == '1'
    assert initial['no_turbo'] == '0'
    for cpu in range(2, 8):
        assert initial[f'cpu{cpu}/scaling_governor'] == 'powersave'
        assert initial[f'cpu{cpu}/scaling_max_freq'] == '4500000'
    rng = random.Random(20261106)
    queue = []
    for rep in range(1, 4):
        cases = ['one', 'two']
        rng.shuffle(cases)
        for case in cases:
            guards = [95, 98]
            rng.shuffle(guards)
            queue.extend({'guard_c': guard, 'case': case, 'rep': rep} for guard in guards)
    protocol = {'seed': 20261106, 'queue': queue, 'retries': 0,
                'scope': 'Operational trial only; no official import; fan automatic',
                'cpu_ram_workload': 'Unchanged shared Exp1 locked profile, original 250-request author control, 30 ICMP sources / 2000 aggregate PPS / 56B',
                'qualification': 'All six planned attempts at candidate complete and pass instrumentation checks; report every rejection/failure',
                'cool_admission': limits, 'profile': initial, 'images': images,
                'source_hashes': hashes, 'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'limits_override': 'Only per-attempt max_cpu_package_c; canonical file stays unchanged',
                'limits': 'N3/case preliminary. Thermal-state duration is not performance loss; no causal heat-only estimate without matched cooling intervention.'}
    write(OUT / 'protocol.json', protocol)
    report = {'status': 'running', 'attempts': [], 'official_imported_samples': 0}

    def unchanged():
        assert profile() == initial, 'Host power/frequency policy changed'
        assert limits_path.read_text() == limits_text, 'Canonical guard changed'
        assert all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest
                   for name, digest in hashes.items()), 'Frozen source changed'

    try:
        for index, task in enumerate(queue, 1):
            unchanged()
            print(f'ATTEMPT {index}/12 {task}', flush=True)
            entry = {**task, 'index': index, 'completed': False}
            report['attempts'].append(entry)
            receipt = OUT / f'admission_{index:02d}.json'
            if not wait_until_cool(cpu_package_temperature_sensor(), limits, receipt):
                entry['status'] = 'admission_unavailable'
                report['status'] = 'paused_admission'
                break
            unchanged()

            def preflight(path):
                unchanged()
                locked_startup(path, images, command)

            run = run_one(task['case'], 'sat', task['rep'], 250, 30, .015,
                          OUT / f"guard{task['guard_c']}/controls/baseline",
                          extra_env=environment('baseline_control', task['case']),
                          sat_mode='paced', sat_payload=56, capture_drain_s=2,
                          capture_snaplen=0, preflight=preflight,
                          temperature_limit_c=task['guard_c'])
            entry['run'] = str(run.relative_to(OUT))
            verify_allocation(run, images)
            verify_cpu_lock(run)
            unchanged()
            for service in ('controller', 'ids'):
                log = subprocess.check_output(['docker', 'logs', f'rcd-{service}'],
                                              stderr=subprocess.STDOUT, text=True)
                (run / f'{service}_stdout.txt').write_text(log)
            outcome = json.loads((run / 'outcome.json').read_text())
            entry['outcome'] = outcome
            if (run / 'environment_invalid.json').exists():
                entry['status'] = 'guard_rejected'
                entry['guard'] = json.loads((run / 'environment_invalid.json').read_text())
            elif not outcome['completed']:
                entry['status'] = 'workload_or_startup_failure'
            else:
                write(run / 'study.json', {'arm': 'baseline_control', **task})
                flows = audit_run(run)
                write(run / 'integrity_run.json', flows)
                metrics = run_metrics(run, OUT, flows)
                entry['metrics'] = metrics
                checks = {'full_reply_coverage': metrics['reply_coverage_min'] == 1,
                          'capture_complete': metrics['capture_missing_ids'] == 0,
                          'ids_complete': metrics['ids_missing_sent_ids'] == 0,
                          'daq_known_no_drop': metrics['daq_counters_known'] and metrics['daq_dropped'] == 0,
                          'load_reports': metrics['generator_reports'] == 30,
                          'load_rate': .9 <= metrics['generator_rate_fraction'] <= 1.1,
                          'alert_schedule': metrics['alert_schedule_success_all'],
                          'control_route': metrics['handover_route_success_all']}
                entry.update(completed=True, checks=checks,
                             status='valid_completed' if all(checks.values()) else 'completed_checks_failed')
            write(OUT / 'readiness.json', report)
            subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'],
                           capture_output=True, check=True)
        else:
            report['status'] = 'all_planned_attempts_recorded'
        unchanged()
    except Exception as error:
        report['status'] = 'failed'
        report['error'] = f'{type(error).__name__}: {error}'
        raise
    finally:
        report['profile_after'] = profile()
        report['canonical_guard_unchanged'] = limits_path.read_text() == limits_text
        report['candidates'] = {}
        for guard in (95, 98):
            attempts = [a for a in report['attempts'] if a['guard_c'] == guard]
            valid = sum(a.get('status') == 'valid_completed' for a in attempts)
            report['candidates'][str(guard)] = {'planned': 6, 'attempted': len(attempts),
                                                'valid_completed': valid, 'qualified': valid == 6}
        write(OUT / 'readiness.json', report)
        subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'],
                       capture_output=True, check=False)
    print(json.dumps({'status': report['status'], 'candidates': report['candidates']}), flush=True)
    print('GUARD_CALIBRATION_WORKFLOW_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
