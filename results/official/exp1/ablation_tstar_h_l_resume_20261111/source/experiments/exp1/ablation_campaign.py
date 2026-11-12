"""Fresh paired grouped ablations after audited baseline/full comparison."""
import argparse
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import sys

from experiments.exp1.baseline_campaign import write
from experiments.exp1.full_campaign import audit_full_stage
from experiments.exp1.run import ROOT


def verify_prerequisites():
    protocol = json.loads((ROOT / 'experiments/exp1/ablation_protocol.json').read_text())
    root = ROOT / protocol['prerequisite_full_root']
    receipt = json.loads((root / 'campaign_receipt.json').read_text())
    completion = json.loads((root / 'completion_audit.json').read_text())
    assert receipt['status'] == completion['status'] == 'PASS'
    assert receipt['checked_runs'] == completion['official_runs'] == 280
    assert (root / 'REPORT.md').is_file()
    manifest = json.loads((root / 'manifest.json').read_text())
    for name, digest in manifest['source_hashes'].items():
        assert hashlib.sha256((root / 'source' / name).read_bytes()).hexdigest() == digest
        # Scheduling and audit count generalization only; no method/metric changes.
        if name not in ('experiments/exp1/run.py', 'experiments/exp1/full_campaign.py'):
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
                raise RuntimeError(f'Method/measurement differs from completed full: {name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root = args.out.resolve()
    if (root / 'manifest.json').exists():
        raise RuntimeError('Fresh ablation root required')
    verify_prerequisites()
    signal.signal(signal.SIGTERM, lambda sig, frame: sys.exit(128 + sig))
    signal.signal(signal.SIGINT, lambda sig, frame: sys.exit(128 + sig))
    try:
        write(root / 'pipeline_state.json', {'phase': 'ablation_campaign', 'planned_runs': 840})
        subprocess.run([sys.executable, '-B', '-u', '-m', 'experiments.exp1.run',
                        '--stage', 'ablation_campaign', '--out', str(root),
                        '--stop-on-operational-anomaly'], cwd=ROOT, check=True)
        receipt = audit_full_stage(root, 'ablation_campaign', 20)
        assert receipt['checked_runs'] == 840
        write(root / 'campaign_receipt.json', receipt)
        write(root / 'pipeline_state.json', {'phase': 'complete', 'official_runs': 840})
    finally:
        subprocess.run(['docker', 'stop', 'rcd-controller', 'rcd-ids', 'rcd-lab'], capture_output=True, check=True)
    print('EXP1_GROUPED_ABLATIONS_840_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
