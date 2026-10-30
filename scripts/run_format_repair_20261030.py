"""P5 offline trial (2026-10-30): canonical-entity outputs -> format-conditioned values -> gate.

Inputs: results/trial/exp3/entity_normalized_repair_20261027 run{1,2}, three models (no LLM call).
Writes generations with provenance and compares canonical vs P5 vs Faker (same corpus) on format
fidelity, gate acceptance, FC, SS_doc, model-value retention, and CC (BERT, paper encoder) on a fixed
200-ID paired subset chosen before scoring (every 5th ID), Llama run1 pair only (CPU cost).
Full CC needs the GPU scorer.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from rcd.honeydata import metrics as M
from rcd.honeydata.format_repair import FormatRepair
from rcd.honeydata.gate import approve
from scripts.eval_format_fidelity_20261030 import SPANS, STEREO, jsd, profile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'results/trial/exp3/entity_normalized_repair_20261027'
OUT = ROOT / 'results/trial/exp3/format_repair_20261030'
MODELS = ['kaggle-vllm__llama-3-8b-instruct', 'kaggle-llamacpp__gpt-oss-20b', 'kaggle-vllm__qwen3-8b']
FAKER = ROOT / 'results/official/exp3/fields_sentence_style/run1/generations/baseline__faker.jsonl'


def load(path):
    return {r['doc_id']: r for r in map(json.loads, path.open()) if r.get('output')}


def score(name, texts, corpus, po, cc_ids, embedder):
    """CC (CPU BERT, ~20 min/arm) only when an embedder is passed: Llama run1 pair; full CC on GPU scorer."""
    pf = profile(list(texts.values()))
    nums = [v for k in ['phone', 'ssn', 'id'] for v in pf[k][1]]
    gate = [approve('c', {i: texts[i]}, [{'name': i, 'text': corpus[i]['text'], 'pii': corpus[i]['pii']}])['approved']
            for i in texts]
    row = {'arm': name, 'docs': len(texts), **{f'jsd_{k}': jsd(po[k][0], pf[k][0]) for k in SPANS},
           'stereotype_rate': sum(bool(STEREO.search(v)) for v in nums) / max(len(nums), 1),
           'distinct_phone_ratio': len(set(pf['phone'][1])) / max(len(pf['phone'][1]), 1),
           'gate_accept': float(np.mean(gate)),
           'FC': float(np.mean([M.fc(corpus[i]['text'], t) for i, t in texts.items()])),
           'SS_doc': float(np.mean([M.ss(corpus[i]['text'], t) for i, t in texts.items()]))}
    if embedder:
        row['CC_bert_subset200'] = float(np.mean([M.cc(corpus[i]['text'], texts[i], embedder) for i in cc_ids]))
    return row


def main():
    corpus = {r['doc_id']: r for r in map(json.loads, (ROOT / 'data/corpus/docs_v2.jsonl').open())}
    po = profile([d['text'] for d in corpus.values()])
    cc_ids = sorted(corpus)[::5]
    try:
        embedder = M.Embedder(M.BERT_MODEL)
    except Exception as e:  # report instead of silently skipping
        print('CC skipped:', repr(e)[:200])
        embedder = None
    rows = []
    faker = {i: r['output'] for i, r in load(FAKER).items()}
    rows.append({'run': 'run1', 'model': 'faker_style_control', **score('faker', faker, corpus, po, cc_ids, None)})
    for run in ['run1', 'run2']:
        (OUT / run / 'generations').mkdir(parents=True, exist_ok=True)
        for model in MODELS:
            src = SRC / run / 'generations' / f'{model}.jsonl'
            base = load(src)
            fr, out, stats = FormatRepair(), {}, {'fields': 0, 'kept_model': 0, 'regenerated': 0}
            with (OUT / run / 'generations' / f'{model}.jsonl').open('w') as fh:
                for i in sorted(base):
                    text, s = fr.repair(corpus[i], base[i]['output'])
                    out[i] = text
                    for k in stats:
                        stats[k] += s[k]
                    fh.write(json.dumps({'doc_id': i, 'output': text, 'processing': 'format-repair-v1',
                                         'format_repair_stats': s, 'parent_file': str(src.relative_to(ROOT)),
                                         'parent_sha256': hashlib.sha256(base[i]['output'].encode()).hexdigest()}) + '\n')
            canon = {i: r['output'] for i, r in base.items()}
            for name, texts in [('canonical', canon), ('canonical+format', out)]:
                cc = embedder if (run, model) == ('run1', MODELS[0]) else None
                row = {'run': run, 'model': model, **score(name, texts, corpus, po, cc_ids, cc)}
                if name != 'canonical':
                    row['model_value_retention'] = stats['kept_model'] / stats['fields']
                rows.append(row)
                print(json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()}), flush=True)
    (OUT / 'comparison.json').write_text(json.dumps(rows, indent=1) + '\n')


if __name__ == '__main__':
    main()
