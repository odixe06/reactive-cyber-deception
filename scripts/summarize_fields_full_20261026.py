"""Audit full scoring coverage and summarize all/holdout results without selecting documents."""
from pathlib import Path
import json
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rcd.honeydata.generate import load_corpus

TRIAL = ROOT / 'results/trial/exp3/fields_full_20261026'
STEMS = ['kaggle-vllm__llama-3-8b-instruct', 'kaggle-llamacpp__gpt-oss-20b']
MODELS = [*STEMS, 'baseline__faker', *(s + '__faithful' for s in STEMS)]
METRICS = ['FC', 'CC_bert_text_idx', 'SS_doc', 'leak']


def main():
    docs = load_corpus(ROOT / 'data/corpus/docs_v2.jsonl')
    all_ids = {d['doc_id'] for d in docs}
    pilot_ids = {d['doc_id'] for d in docs[:100]}
    holdout = all_ids - pilot_ids
    assert len(all_ids) == 1000 and len(holdout) == 900
    rows, paired = [], []
    for run in [1, 2]:
        folder = TRIAL / f'run{run}'
        summary = json.loads((folder / 'summary.json').read_text())
        frames = {}
        assert summary['primary']['CC'] == 'CC_bert_text_idx'
        assert summary['primary']['SS'] == 'SS_doc'
        for model in MODELS:
            frame = pd.read_csv(folder / f'metrics/{model}.csv').set_index('doc_id')
            assert len(frame) == 1000 and set(frame.index) == all_ids and frame.index.is_unique
            assert summary['models'][model]['n'] == 1000
            assert frame[METRICS].notna().all().all()
            frames[model] = frame
            for subset, ids in [('all_1000', all_ids), ('holdout_900', holdout)]:
                d = frame.loc[sorted(ids)]
                row = dict(run=run, model=model, subset=subset, n=len(d),
                           residue_docs=int((d.residue > 0).sum()), leak_docs=int((d.leak > 0).sum()),
                           **{metric: float(d[metric].mean()) for metric in METRICS})
                if subset == 'all_1000':
                    row['SS_corpus'] = summary['models'][model]['SS_corpus']
                rows.append(row)
        for model in STEMS:
            for subset, ids in [('all_1000', all_ids), ('holdout_900', holdout)]:
                delta = frames[model].loc[sorted(ids), METRICS] - frames[model + '__faithful'].loc[sorted(ids), METRICS]
                paired.append(dict(run=run, model=model, subset=subset, n=len(delta),
                                   **{metric: float(delta[metric].mean()) for metric in METRICS}))
    df = pd.DataFrame(rows)
    df.to_csv(TRIAL / 'comparison.csv', index=False)
    pd.DataFrame(paired).to_csv(TRIAL / 'paired_deltas.csv', index=False)
    # Mean of two run means; duplicated Faker is one deterministic control, not two independent generations.
    means = df.groupby(['model', 'subset'], sort=False)[METRICS + ['residue_docs', 'leak_docs']].mean()
    means.to_csv(TRIAL / 'comparison_mean.csv')
    (TRIAL / 'coverage_audit.json').write_text(json.dumps({
        'runs': [1, 2], 'models': MODELS, 'all_ids': sorted(all_ids), 'pilot_ids': sorted(pilot_ids),
        'holdout_n': len(holdout), 'all_scored': True,
        'selection': 'Every corpus ID retained; holdout excludes only the 100 predefined pilot IDs.',
        'faker_control': 'Same deterministic documents repeated across run files; not independent replicates.'}, indent=2))
    print(means.round(6).to_string())


if __name__ == '__main__':
    main()
