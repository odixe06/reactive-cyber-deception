"""Build Qwen3-8B faithful + fields notebooks; no upload or GPU launch."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'kaggle'))
import gen_batch_notebook as gen

trial = Path(__file__).resolve().parent
corpus = ROOT / 'data/corpus/docs_v2.jsonl'
gen.CHUNK = 50  # append/progress twice as often as chunk100; sampling seeds remain per document
jobs = []
for strategy, owner, budget in [('faithful', 'odixe0502', 180), ('fields-json', 'minhtran0601', 140)]:
    mode = 'faithful' if strategy == 'faithful' else 'fields'
    output = ROOT / f'kaggle/build/qwen3-{mode}-20261026'
    dataset_slug = f'rcd-qwen3-{mode}-v2-20261026'
    for k in [0, 1]:
        gen.build(owner, ['qwen3-8b'], [1, 2], corpus, output, (k, 2), budget=budget, strategy=strategy)
        kernel = output / 'kernel'
        # vLLM shards use the same local kernel directory; preserve one directory per shard.
        import shutil
        target = output / f'kernel-s{k}'
        shutil.copytree(kernel, target, dirs_exist_ok=True)
        p = target / 'kernel-metadata.json'
        meta = json.loads(p.read_text())
        slug = f'rcd-qwen3-{mode}-s{k}-20261026'
        meta.update(id=f'{owner}/{slug}', title=slug, dataset_sources=[f'{owner}/{dataset_slug}'])
        p.write_text(json.dumps(meta, indent=2))
        assert meta['is_private'] and meta['machine_shape'] == 'NvidiaTeslaT4'
        jobs.append({'kernel': meta['id'], 'strategy': strategy, 'shard': [k, 2], 'runs': [1, 2],
                     'build_dir': str(target.relative_to(ROOT)), 'dataset_dir': str((output/'dataset').relative_to(ROOT)),
                     'dataset': f'{owner}/{dataset_slug}', 'budget_min': budget,
                     'output_dir': f'kaggle/out/{slug}', 'expected_docs_per_run': 500})
    p = output / 'dataset/dataset-metadata.json'
    meta = json.loads(p.read_text());meta.update(id=f'{owner}/{dataset_slug}', title=dataset_slug)
    p.write_text(json.dumps(meta, indent=2))
manifest = {'model': gen.MODELS['qwen3-8b'], 'precision': 'fp16 vLLM TP2', 'thinking': False,
            'params': gen.PARAMS, 'chunk': gen.CHUNK, 'runs': [1, 2], 'docs_per_strategy_per_run': 1000,
            'corpus': str(corpus.relative_to(ROOT)), 'corpus_sha256': hashlib.sha256(corpus.read_bytes()).hexdigest(),
            'head_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'code_sha256': {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
                ['kaggle/gen_batch_notebook.py','rcd/honeydata/processing.py','rcd/honeydata/ablation.py']},
            'shutdown_policy': 'User explicitly allows these cloud jobs to continue after local shutdown; pull when complete.',
            'budget_basis': 'Conservative v2 estimate, faithful180min/fields140min incl setup; not measured Qwen v2 speed. Stall20min; chunk50 reduces progress gaps.',
            'jobs': jobs}
(trial/'experiment.json').write_text(json.dumps(manifest, indent=2))
print('Qwen3 full:', len(jobs), 'private kernels built; both strategies2x1000, no GPUs launched.')
