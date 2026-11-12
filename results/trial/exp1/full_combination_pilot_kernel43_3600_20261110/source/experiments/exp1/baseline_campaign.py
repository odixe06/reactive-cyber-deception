"""Validate the selected runtime, then run a fresh author baseline; never import trials."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import signal

from experiments.exp1.run import ROOT, run_folder, tasks
from rcd.netexp.analyze_exp1_integrity import run_metrics


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')


def audit_stage(root, stage, repetitions):
    manifest = json.loads((root / 'manifest.json').read_text())
    if (root / 'pause_checkpoint.json').exists():
        raise RuntimeError('Stage paused by operational guard; preserve raw, do not advance')
    exclusions = ROOT / 'results/trial/exp1/runtime_exclusions' / root.name
    if stage == 'baseline_runtime_validation' and any(exclusions.glob('*/exclusion.json')):
        raise RuntimeError('Runtime validation had an operational exclusion; do not advance')
    for name, digest in manifest['source_hashes'].items():
        if (hashlib.sha256((root / 'source' / name).read_bytes()).hexdigest() != digest
                or hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest):
            raise RuntimeError(f'Frozen source mismatch: {name}')
    checked = []
    for rep in range(1, repetitions + 1):
        for task in tasks(stage, rep):
            run = run_folder(root, task, rep)
            for name in ('outcome.json', 'meta.json', 'integrity_run.json', 'study.json',
                         'cpu_lock_before_workload.json', 'cpu_lock.json', 'allocation.json',
                         'background_budget_before_workload.json', 'background_budget_after_workload.json'):
                if not (run / name).is_file():
                    raise RuntimeError(f'Missing stage artifact: {run / name}')
            outcome = json.loads((run / 'outcome.json').read_text())
            if (run / 'environment_invalid.json').exists():
                raise RuntimeError(f'Operational rejection remains in stage: {run}')
            flows = json.loads((run / 'integrity_run.json').read_text())
            metric = run_metrics(run, root, flows)
            if stage == 'baseline_runtime_validation':
                if not outcome['completed'] or outcome['returncode'] != 0:
                    raise RuntimeError(f'Runtime validation incomplete: {run}')
                if not metric['daq_counters_known'] or metric['daq_dropped'] != 0:
                    raise RuntimeError(f'Capture runtime validation failed: {run}')
                if task[2] == 'sat' and not (metric['generator_reports'] == 30
                        and .9 <= metric['generator_rate_fraction'] <= 1.1):
                    raise RuntimeError(f'ICMP delivery runtime validation failed: {run}')
            # Redirect, application and detector failures remain scientific outcomes.
            checked.append({'run': str(run.relative_to(root)), 'outcome': outcome})
    return {'stage': stage, 'checked_runs': len(checked), 'runs': checked,
            'official_imported_samples': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validation-out', type=Path)
    parser.add_argument('--official-out', type=Path, required=True)
    parser.add_argument('--official-only', action='store_true',
                        help='Run fresh official data after separately audited runtime validation')
    parser.add_argument('--stop-on-operational-anomaly', action='store_true')
    args = parser.parse_args()
    if args.official_only == bool(args.validation_out):
        parser.error('Choose --validation-out or --official-only')
    official = args.official_out.resolve()
    validation = args.validation_out.resolve() if args.validation_out else None
    stages = ([('baseline_runtime_validation', validation, 1)] if validation else [])
    stages.append(('baseline_campaign', official, 20))
    if validation == official or any((p / 'manifest.json').exists() for _, p, _ in stages):
        raise RuntimeError('Fresh separate validation and official roots required')
    status_root = validation or official
    status_root.mkdir(parents=True, exist_ok=True)
    signal.signal(signal.SIGTERM, lambda sig, frame: sys.exit(128 + sig))
    signal.signal(signal.SIGINT, lambda sig, frame: sys.exit(128 + sig))
    status = status_root / 'pipeline_state.json'
    try:
        for stage, root, repetitions in stages:
            write(status, {'phase': stage, 'official_started': stage == 'baseline_campaign',
                           'fixed_background_budget_required': True})
            print(f'BASELINE_PIPELINE_STAGE {stage} {root}', flush=True)
            command = [sys.executable, '-B', '-u', '-m', 'experiments.exp1.run',
                       '--stage', stage, '--out', str(root)]
            if args.stop_on_operational_anomaly:
                command.append('--stop-on-operational-anomaly')
            subprocess.run(command, cwd=ROOT, check=True)
            receipt = audit_stage(root, stage, repetitions)
            write(root / 'campaign_receipt.json', receipt)
        write(status, {'phase': 'complete', 'official_started': True, 'official_runs': 280})
    finally:
        subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'],
                       capture_output=True, check=True)
    print('EXP1_FRESH_BASELINE_280_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
