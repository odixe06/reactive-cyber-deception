"""Six matched loaded author controls after an owner-applied lab-only ceiling."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
REFERENCE = ROOT / 'results/trial/exp1/guard_calibration_20261106'
sys.path.insert(0, str(ROOT))
from scripts.exp1_cpu_frequency import snapshot
from experiments.exp1.run import locked_startup
from experiments.exp1.resources import verify_allocation
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.study import environment
from rcd.netexp.run_exp1 import run_one, cpu_package_temperature_sensor
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.analyze_exp1_integrity import audit_run, run_metrics


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def main():
    os.chdir(ROOT)
    assert not (OUT / 'protocol.json').exists(), 'Use fresh root; do not overwrite attempts'
    reference = json.loads((REFERENCE / 'protocol.json').read_text())
    probe = json.loads((REFERENCE / 'frequency_probe.json').read_text())
    expected = probe['expected']
    assert snapshot() == expected, 'Owner must apply and confirm 4GHz profile first'
    limits_path = ROOT / 'experiments/measurement_limits.json'
    limits_text = limits_path.read_text()
    limits = json.loads(limits_text)
    queue = [task for task in reference['queue'] if task['guard_c'] == 98]
    assert len(queue) == 6
    hashes = dict(reference['source_hashes'])
    for path in (ROOT / 'scripts/exp1_cpu_frequency.py', Path(__file__)):
        hashes[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    images = reference['images']
    command = ['ryu-manager', '--default-log-level', '30', '--ofp-tcp-listen-port', '6653',
               'rcd_controller.author_baseline']
    protocol = {'queue': queue, 'profile': expected, 'ac_online': '1', 'source_hashes': hashes,
                'images': images, 'cool_admission': limits, 'max_cpu_package_c_trial': 98,
                'reference': str(REFERENCE.relative_to(ROOT)), 'official_imported_samples': 0,
                'qualification': '6/6 planned attempts complete plus integrity/load checks; prefer cap only if operating stability improves, throughput falls <=5% and RTTp99 rises <=5% for each case versus uncapped reference; N3/case screening with batch-confounding limitation',
                'unchanged': 'CPU/RAM lock, governor/EPP/minimum/turbo/host policies, automatic fan, original 250-request author controls, 30 ICMP sources / 2000 aggregate PPS / 56B, common metrics/analyzer',
                'canonical_guard_sha256': hashlib.sha256(limits_text.encode()).hexdigest()}
    write(OUT / 'protocol.json', protocol)
    report = {'status': 'running', 'attempts': [], 'planned': 6, 'official_imported_samples': 0}

    def unchanged():
        assert snapshot() == expected, 'Host power/frequency policy changed'
        assert Path('/sys/class/power_supply/ACAD/online').read_text().strip() == '1'
        assert limits_path.read_text() == limits_text, 'Canonical guard changed'
        assert all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == value
                   for name, value in hashes.items()), 'Frozen source changed'

    try:
        for index, task in enumerate(queue, 1):
            unchanged()
            print(f'ATTEMPT {index}/6 {task}', flush=True)
            entry = {**task, 'index': index, 'completed': False}
            report['attempts'].append(entry)
            if not wait_until_cool(cpu_package_temperature_sensor(), limits, OUT / f'admission_{index:02d}.json'):
                entry['status'] = 'admission_unavailable'
                report['status'] = 'paused_admission'
                break

            def preflight(path):
                unchanged()
                locked_startup(path, images, command)

            run = run_one(task['case'], 'sat', task['rep'], 250, 30, .015,
                          OUT / 'guard98/controls/baseline',
                          extra_env=environment('baseline_control', task['case']),
                          sat_mode='paced', sat_payload=56, capture_drain_s=2, capture_snaplen=0,
                          preflight=preflight, temperature_limit_c=98)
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
                checks = {'full_reply_coverage': metrics['reply_coverage_min'] == 1,
                          'capture_complete': metrics['capture_missing_ids'] == 0,
                          'ids_complete': metrics['ids_missing_sent_ids'] == 0,
                          'daq_known_no_drop': metrics['daq_counters_known'] and metrics['daq_dropped'] == 0,
                          'load_reports': metrics['generator_reports'] == 30,
                          'load_rate': .9 <= metrics['generator_rate_fraction'] <= 1.1,
                          'alert_schedule': metrics['alert_schedule_success_all'],
                          'control_route': metrics['handover_route_success_all']}
                entry.update(completed=True, metrics=metrics, checks=checks,
                             status='valid_completed' if all(checks.values()) else 'completed_checks_failed')
            write(OUT / 'readiness.json', report)
            subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], capture_output=True, check=True)
        else:
            report['status'] = 'all_planned_attempts_recorded'
        unchanged()
    except Exception as error:
        report.update(status='failed', error=f'{type(error).__name__}: {error}')
        raise
    finally:
        report['profile_after'] = snapshot()
        report['valid_completed'] = sum(a.get('status') == 'valid_completed' for a in report['attempts'])
        report['canonical_guard_unchanged'] = limits_path.read_text() == limits_text
        write(OUT / 'readiness.json', report)
        subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], capture_output=True, check=False)
    print(json.dumps({'status': report['status'], 'valid_completed': report['valid_completed']}), flush=True)
    print('FREQUENCY_CAP_TRIAL_WORKFLOW_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
