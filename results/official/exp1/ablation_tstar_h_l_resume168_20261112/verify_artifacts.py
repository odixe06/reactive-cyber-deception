"""Six-root artifact inventory; scientific raw re-audit follows completion."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from experiments.exp1.run import ROOT, run_folder, tasks

parser = argparse.ArgumentParser()
parser.add_argument('--prefix-only', action='store_true')
args = parser.parse_args()
leaf = Path(__file__).resolve().parent
first = ROOT / 'results/official/exp1/ablation_tstar_h_l_kernel43_3600_20261110'
second = ROOT / 'results/official/exp1/ablation_tstar_h_l_resume_20261111'
third = ROOT / 'results/official/exp1/ablation_tstar_h_l_resume462_20261111'
fourth = ROOT / 'results/official/exp1/ablation_tstar_h_l_resume378_20261111'
fifth = ROOT / 'results/official/exp1/ablation_tstar_h_l_resume252_20261112'
cohorts = [(first, 1, 4), (second, 5, 9), (third, 10, 11), (fourth, 12, 14), (fifth, 15, 16)]
if not args.prefix_only:
    cohorts.append((leaf, 17, 20))
rows, inventories = [], []
required = ('outcome.json', 'meta.json', 'integrity_run.json', 'study.json',
            'cpu_lock_before_workload.json', 'cpu_lock.json', 'allocation.json',
            'startup.json', 'host_policy_before_workload.json',
            'host_policy_after_workload.json', 'background_budget_before_workload.json',
            'background_budget_after_workload.json')
retained = json.loads((fifth / 'prefix672_inventory.json').read_text())
assert retained['total_runs'] == 672 and retained['status'] == 'PREFIX_ARTIFACTS_AND_RAW_AUDITS_VERIFIED'
previous = None
for root, start, end in cohorts:
    manifest = json.loads((root / 'manifest.json').read_text())
    assert manifest['stage'] == 'ablation_campaign' and manifest['first_rep'] == start
    if previous is not None:
        continuation = manifest['continuation']
        assert continuation['parent'] == str(previous.relative_to(ROOT))
        assert continuation['parent_manifest_sha256'] == hashlib.sha256((previous / 'manifest.json').read_bytes()).hexdigest()
        assert continuation['inherited_complete_reps'] == list(range(1, start))
    for name, digest in manifest['source_hashes'].items():
        assert hashlib.sha256((root / 'source' / name).read_bytes()).hexdigest() == digest, name
        if root != first:
            assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    if root != leaf:
        assert hashlib.sha256((root / 'partial_audit.json').read_bytes()).hexdigest() == retained['raw_audit_receipts'][str(root.relative_to(ROOT))]
        saved = next(v for v in retained['lineage'] if v['root'] == str(root.relative_to(ROOT)))
        assert hashlib.sha256((root / 'manifest.json').read_bytes()).hexdigest() == saved['manifest_sha256']
        audit = json.loads((root / 'partial_audit.json').read_text())
        assert audit['status'] == 'PASS_COMPLETE_PREFIX_ONLY'
        assert audit['checked_runs'] == (end - start + 1) * 42
    else:
        assert not (root / 'pause_checkpoint.json').exists()
        assert len(manifest['plan']) == 168 and manifest['last_rep'] == 20
        assert not any((ROOT / 'results/trial/exp1/runtime_exclusions' / root.name).glob('*/exclusion.json'))
    mapping = json.loads((root / 'control_map.json').read_text())
    for rep in range(start, end + 1):
        for task in tasks('ablation_campaign', rep):
            run = run_folder(root, task, rep)
            assert not (run / 'environment_invalid.json').exists(), str(run)
            assert all((run / name).is_file() for name in required), str(run)
            relative = str(run.relative_to(root))
            if relative in mapping:
                assert (root / mapping[relative] / 'meta.json').is_file()
            rows.append({'root': str(root.relative_to(ROOT)), 'run': relative, 'rep': rep,
                         'boot_id': manifest['boot_id'],
                         'outcome': json.loads((run / 'outcome.json').read_text())})
    assert len(list(root.rglob('meta.json'))) == (end - start + 1) * 42
    inventories.append({'root': str(root.relative_to(ROOT)), 'first_rep': start,
                        'last_rep': end, 'runs': (end-start+1)*42,
                        'manifest_sha256': hashlib.sha256((root / 'manifest.json').read_bytes()).hexdigest()})
    previous = root
assert len(rows) == (672 if args.prefix_only else 840)
receipt = {'status': 'PREFIX_ARTIFACTS_VERIFIED' if args.prefix_only else 'ARTIFACTS_COMPLETE_RAW_REAUDIT_PENDING',
           'total_runs': len(rows), 'retained_runs': 672, 'new_runs': 0 if args.prefix_only else 168,
           'trial_imports': 0, 'raw_audit_pending': not args.prefix_only,
           'lineage': inventories, 'runs': rows}
(leaf / ('prefix_inventory.json' if args.prefix_only else 'continuation_receipt.json')).write_text(json.dumps(receipt, indent=2)+'\n')
print('PREFIX672_ARTIFACTS_VERIFIED' if args.prefix_only else 'EXP1_ABLATION_RESUME168_ARTIFACTS_COMPLETE', flush=True)
