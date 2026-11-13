"""Audit independent full runtime validation, then collect fresh full/control data."""
import argparse
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import sys

from experiments.exp1.baseline_campaign import audit_stage, write
from experiments.exp1.run import ROOT, run_folder, tasks
from experiments.exp1.study import config
from rcd.netexp.analyze_exp1_integrity import audit_run, run_metrics


def verify_prerequisites():
    protocol = json.loads((ROOT / 'experiments/exp1/full_protocol.json').read_text())
    for field, count in (('pilot_audit', 23), ('baseline_reference', 280)):
        path = ROOT / protocol[field]
        receipt = json.loads(path.read_text())
        assert receipt['status'] == 'PASS'
        assert receipt['runs' if field == 'pilot_audit' else 'total_runs'] == count
        root = path.parent
        manifest = json.loads((root / 'manifest.json').read_text())
        for name, digest in manifest['source_hashes'].items():
            if hashlib.sha256((root / 'source' / name).read_bytes()).hexdigest() != digest:
                raise RuntimeError(f'Prerequisite snapshot changed: {name}')
            # Only scheduling changes; measurement/method/config must remain fixed.
            if name != 'experiments/exp1/run.py' and hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
                raise RuntimeError(f'Prerequisite measurement source changed: {name}')


def audit_full_stage(root, stage, repetitions):
    receipt = audit_stage(root, stage, repetitions)
    manifest = json.loads((root / 'manifest.json').read_text())
    exclusions = ROOT / 'results/trial/exp1/runtime_exclusions' / root.name
    if any(exclusions.glob('*/exclusion.json')):
        raise RuntimeError('Operational exclusion; do not advance or replace samples')
    rows = []
    for rep in range(1, repetitions + 1):
        for task in tasks(stage, rep):
            run = run_folder(root, task, rep)
            flows = audit_run(run)
            if flows != json.loads((run / 'integrity_run.json').read_text()):
                raise RuntimeError(f'Raw integrity differs: {run}')
            row = run_metrics(run, root, flows)
            if not row['daq_counters_known'] or row['daq_dropped'] != 0:
                raise RuntimeError(f'DAQ evidence failed: {run}')
            if task[2] == 'sat' and not (row['generator_reports'] == 30
                    and .9 <= row['generator_rate_fraction'] <= 1.1):
                raise RuntimeError(f'ICMP delivery failed: {run}')
            allocation = json.loads((run / 'allocation.json').read_text())
            assert allocation == json.loads((run / 'allocation_before_workload.json').read_text())
            for name, (cpu, ram) in {'/rcd-controller': ('2', 2*2**30),
                    '/rcd-lab': ('4-7', 6*2**30), '/rcd-ids': ('4-7', 2**30)}.items():
                assert allocation[name] == dict(cpuset=cpu, memory=ram, memory_swap=ram, image=manifest['images'][name])
            assert json.loads((run / 'cpu_lock.json').read_text()) == json.loads(
                (run / 'cpu_lock_before_workload.json').read_text()) == manifest['resource_profile']
            for phase in ('before_workload', 'after_workload'):
                assert json.loads((run / f'host_policy_{phase}.json').read_text()) == manifest['host_policy']
                budget = json.loads((run / f'background_budget_{phase}.json').read_text())
                for field in ('cpu_max', 'cpus', 'io_max'):
                    assert budget[field] == json.loads((root / 'background_budget_campaign_start.json').read_text())[field]
            command = ['ryu-manager', '--default-log-level', '30', '--ofp-tcp-listen-port', '6653', 'rcd_controller.app']
            startup = json.loads((run / 'startup.json').read_text())
            assert all(s['running'] for s in startup.values())
            assert startup['/rcd-controller']['command'] == command
            assert json.loads((run / 'study.json').read_text()) == dict(arm=task[0], config=config(task[0], task[1]), command=command)
            # App/detector/redirect failures are observations, never audit selection criteria.
            rows.append(row)
    assert len(rows) == sum(len(tasks(stage, rep)) for rep in range(1, repetitions + 1))
    write(root / 'audit_recomputed_metrics.json', rows)
    receipt.update(status='PASS', raw_recomputed=True, official_imported_samples=0)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validation-out', type=Path, required=True)
    parser.add_argument('--official-out', type=Path, required=True)
    args = parser.parse_args()
    validation, official = args.validation_out.resolve(), args.official_out.resolve()
    if validation == official or any((p / 'manifest.json').exists() for p in (validation, official)):
        raise RuntimeError('Fresh separate validation and official roots required')
    verify_prerequisites()
    signal.signal(signal.SIGTERM, lambda sig, frame: sys.exit(128 + sig))
    signal.signal(signal.SIGINT, lambda sig, frame: sys.exit(128 + sig))
    try:
        for stage, root, repetitions in [('full_runtime_validation', validation, 1), ('full_campaign', official, 20)]:
            write(validation / 'pipeline_state.json', {'phase': stage, 'official_started': stage == 'full_campaign'})
            subprocess.run([sys.executable, '-B', '-u', '-m', 'experiments.exp1.run', '--stage', stage,
                            '--out', str(root), '--stop-on-operational-anomaly'], cwd=ROOT, check=True)
            write(root / 'campaign_receipt.json', audit_full_stage(root, stage, repetitions))
        write(validation / 'pipeline_state.json', {'phase': 'complete', 'official_runs': 280})
    finally:
        subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], capture_output=True, check=True)
    print('EXP1_FRESH_FULL_280_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
