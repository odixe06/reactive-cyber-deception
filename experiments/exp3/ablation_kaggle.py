"""Build and launch one guarded paired ablation evaluator per model/account."""
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'kaggle'))
from eval_notebook import build
from scripts.kaggle.kaggle_account import account_quota


def main():
    root = ROOT / 'results/official/exp3/canonical_ablation_20261118'
    audit = json.loads((root / 'derivation_audit.json').read_text())
    assert len(audit['checks']) == 8
    ledger_lock = threading.Lock()
    tasks = [('m3', 'outlookcheck'), ('m0', 'dinhan25'), ('m1', 'novahihi'), ('m2', 'heykewtiie')]
    env = {**os.environ, 'PATH': str(Path(sys.executable).parent) + ':' + os.environ.get('PATH', '')}

    def launch(task):
        prefix, owner = task
        slug = f'rcd-exp3-ablation-{prefix}-20261118'
        path = ROOT / 'kaggle/build' / slug
        receipt = root / f'launch_{prefix}.json'
        assert not receipt.exists(), 'Launch already recorded; inspect before reusing this slug'
        q = account_quota(owner)
        assert q['gpu_reserved'] == 0 and q['gpu_left'] >= 1, f'{owner}: unavailable GPU slot/quota'
        models = sorted(p.stem for p in (root / 'run1/generations').glob(f'{prefix}__*.jsonl'))
        assert len(models) == 7
        build(owner, [1, 2], models, ROOT / 'data/corpus/docs_v2.jsonl', root, path, 35,
              slug=slug, dataset_slug=slug + '-bundle')
        commands = [('dataset', ['kaggle', 'datasets', 'create', '-p', str(path / 'dataset')]),
                    ('push', ['kaggle', 'kernels', 'push', '-p', str(path / 'kernel')])]
        for stage, args in commands:
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/kaggle/kaggle_as.py'), owner, '--', *args],
                                    env=env, cwd=ROOT, capture_output=True, text=True, timeout=600)
            (path / f'{stage}.log').write_text(result.stdout + result.stderr)
            assert result.returncode == 0, f'{owner}/{slug}: {stage} failed; inspect {path}/{stage}.log'
            if stage == 'push':
                now = datetime.now().astimezone().isoformat()
                with ledger_lock, (ROOT / 'docs/operation/kaggle-runs.md').open('a') as f:
                    f.write(f'\n| `{owner}/{slug}` v1 | {now} | {audit["models"][prefix]} full/baseline/Faker+4LOO,2×7×1000;private2T4,pinimage,35min/stall20 | PUSHv1PASS;pendingaudit | `kaggle/out/{slug}/` |\n')
        data = {'owner': owner, 'kernel': f'{owner}/{slug}', 'version': 1, 'model': audit['models'][prefix],
                'prefix': prefix, 'quota': q, 'expected_cells': 14, 'docs_per_cell': 1000,
                'budget_minutes': 35, 'stall_seconds': 1200}
        receipt.write_text(json.dumps(data, indent=2) + '\n')
        print('ABLATION_PUSHED', data['kernel'], audit['models'][prefix], flush=True)
        return data

    with ThreadPoolExecutor(4) as pool:
        launches = list(pool.map(launch, tasks))
    (root / 'launches.json').write_text(json.dumps(launches, indent=2) + '\n')
    print('CANONICAL_ABLATION_KAGGLE_PUSH_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
