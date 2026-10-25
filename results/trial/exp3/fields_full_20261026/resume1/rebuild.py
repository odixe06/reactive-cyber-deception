"""Rebuild the two missing-ID notebooks; does not upload data or start GPU sessions."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'kaggle'))
from gen_batch_notebook import build

folder = Path(__file__).resolve().parent
manifest = json.loads((folder / 'manifest.json').read_text())
corpus = folder / 'corpus_missing_run2.jsonl'
assert hashlib.sha256(corpus.read_bytes()).hexdigest() == manifest['corpus_sha256']
assert {r['doc_id'] for r in map(json.loads, corpus.open())} == set(manifest['missing_ids'])
for job in manifest['jobs']:
    owner, slug = job['kernel'].split('/')
    kernel = ROOT / job['build_dir']
    output = kernel.parent
    build(owner, [job['model']], job['runs'], corpus, output, tuple(job['shard']),
          budget=job['budget_min'], strategy='fields-json')
    dataset_slug = 'rcd-fields-missing-r2-20261026'
    p = kernel / 'kernel-metadata.json'
    meta = json.loads(p.read_text())
    meta.update(id=job['kernel'], title=slug, dataset_sources=[f'{owner}/{dataset_slug}'])
    p.write_text(json.dumps(meta, indent=2))
    p = output / 'dataset/dataset-metadata.json'
    meta = json.loads(p.read_text())
    meta.update(id=f'{owner}/{dataset_slug}', title=dataset_slug)
    p.write_text(json.dumps(meta, indent=2))
    assert hashlib.sha256((output / 'dataset/prompts.jsonl').read_bytes()).hexdigest() == manifest['prompt_validation']['resume_prompts_sha256']
print('Notebooks rebuilt; upload/push separately only when needed.')
