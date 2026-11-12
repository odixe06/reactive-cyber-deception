"""Check an owner-selected firmware Performance mode on unchanged loaded controls."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from experiments.exp1.run import locked_startup
from experiments.exp1.resources import verify_allocation
from experiments.cpu_lock import verify_cpu_lock
from experiments.exp1.study import environment
from rcd.netexp.run_exp1 import run_one, cpu_package_temperature_sensor
from rcd.netexp.measurement_guard import wait_until_cool
from rcd.netexp.analyze_exp1_integrity import audit_run, run_metrics

OUT = Path(__file__).resolve().parent
LIMITS = json.loads((ROOT / 'experiments/measurement_limits.json').read_text())
IMAGES = json.loads((ROOT / 'experiments/exp1/image_manifest.json').read_text())['images']
CMD = ['ryu-manager', '--default-log-level', '30', '--ofp-tcp-listen-port', '6653', 'rcd_controller.author_baseline']


def mode():
    return {key: Path(path).read_text().strip() for key, path in {
        'platform_profile': '/sys/firmware/acpi/platform_profile',
        'governor': '/sys/devices/system/cpu/cpu2/cpufreq/scaling_governor',
        'epp': '/sys/devices/system/cpu/cpu2/cpufreq/energy_performance_preference',
        'min_freq': '/sys/devices/system/cpu/cpu2/cpufreq/scaling_min_freq',
        'max_freq': '/sys/devices/system/cpu/cpu2/cpufreq/scaling_max_freq',
        'no_turbo': '/sys/devices/system/cpu/intel_pstate/no_turbo',
        'ac_online': '/sys/class/power_supply/ACAD/online',
    }.items()}


def main():
    os.chdir(ROOT)
    baseline = ROOT / 'results/official/exp1/paper_baseline_locked_20261106'
    manifest = json.loads((baseline / 'manifest.json').read_text())
    source_hashes = manifest['source_hashes']
    profile = mode()
    assert profile['platform_profile'] == 'performance'
    report = {'status': 'running', 'mode': profile, 'source_hashes': source_hashes,
              'cases': [], 'official_imported_samples': 0}
    try:
        for case in ['one', 'two']:
            assert all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest for name, digest in source_hashes.items())
            assert mode() == profile
            if not wait_until_cool(cpu_package_temperature_sensor(), LIMITS, OUT / 'admission.json'):
                report['status'] = 'not_ready_admission'
                break
            run = run_one(case, 'sat', 1, 250, 30, .015, OUT / 'controls/baseline',
                          extra_env=environment('baseline_control', case), sat_mode='paced',
                          sat_payload=56, capture_drain_s=2, capture_snaplen=0,
                          preflight=lambda path: locked_startup(path, IMAGES, CMD),
                          temperature_limit_c=LIMITS['max_cpu_package_c'])
            verify_allocation(run, IMAGES)
            verify_cpu_lock(run)
            assert mode() == profile
            if (run / 'environment_invalid.json').exists():
                report['cases'].append({'case': case, 'completed': False, 'guard_rejected': True,
                                        'run': str(run.relative_to(OUT))})
                report['status'] = 'not_ready_guard_rejection'
                break
            assert json.loads((run / 'outcome.json').read_text())['completed']
            for service in ['controller', 'ids']:
                text = subprocess.check_output(['docker', 'logs', f'rcd-{service}'], stderr=subprocess.STDOUT, text=True)
                (run / f'{service}_stdout.txt').write_text(text)
            flows = audit_run(run)
            (run / 'integrity_run.json').write_text(json.dumps(flows, indent=2) + '\n')
            metrics = run_metrics(run, OUT, flows)
            assert metrics['reply_coverage_min'] == 1
            assert metrics['capture_missing_ids'] == metrics['ids_missing_sent_ids'] == metrics['daq_dropped'] == 0
            assert metrics['daq_counters_known'] and metrics['generator_reports'] == 30
            assert .9 <= metrics['generator_rate_fraction'] <= 1.1
            assert metrics['alert_schedule_success_all']
            report['cases'].append({'case': case, 'completed': True, 'guard_rejected': False,
                                    'run': str(run.relative_to(OUT)), 'metrics': metrics})
        else:
            report['status'] = 'ready_preliminary_n1_per_case'
        assert all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest for name, digest in source_hashes.items())
        report['mode_after'] = mode()
        (OUT / 'readiness.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps({'status': report['status'], 'cases_completed': sum(c['completed'] for c in report['cases'])}), flush=True)
    finally:
        subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], capture_output=True, check=False)
    print('PERFORMANCE_CHECK_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
