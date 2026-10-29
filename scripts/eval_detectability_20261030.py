"""Exp3 detectability (2026-10-30, metric outside the paper): can a simple attacker-side classifier
tell an original document from its honeydata version? Offline on existing outputs, no LLM calls.

Per generator: originals (label 0) vs generated (label 1) for the same doc IDs; char 3-5-gram
TF-IDF + logistic regression; 5-fold CV grouped by doc ID so both versions of a document stay in
one fold. AUC 0.5 = indistinguishable to this classifier, 1.0 = trivially separable. A low AUC
only rules out this attacker model, not a human or an LLM judge.
"""
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/trial/exp3/detectability_20261030'
SOURCES = {'faithful_v2': 'results/official/exp3/v2', 'hybrid': 'results/official/exp3/fields_sentence_style',
           'qwen': 'results/official/exp3/qwen3_fields_sentence_style',
           'canonical_entity': 'results/trial/exp3/entity_normalized_repair_20261027'}


def outputs(path):
    rows = {}
    for line in path.open():
        r = json.loads(line)
        if r.get('output'):
            rows[r['doc_id']] = r['output']
    return rows


def auc(orig, fake):
    ids = sorted(set(orig) & set(fake))
    X = [orig[i] for i in ids] + [fake[i] for i in ids]
    y = np.r_[np.zeros(len(ids)), np.ones(len(ids))]
    g = np.r_[np.arange(len(ids)), np.arange(len(ids))]
    scores = np.zeros(len(y))
    for tr, te in GroupKFold(5).split(X, y, g):
        vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), min_df=2, sublinear_tf=True, max_features=200000)
        clf = LogisticRegression(max_iter=2000, C=4.0)
        clf.fit(vec.fit_transform([X[i] for i in tr]), y[tr])
        scores[te] = clf.decision_function(vec.transform([X[i] for i in te]))
    return float(roc_auc_score(y, scores)), len(ids)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    orig = {json.loads(l)['doc_id']: json.loads(l)['text'] for l in (ROOT / 'data/corpus/docs_v2.jsonl').open()}
    rows, done = [], set()
    for cohort, rel in SOURCES.items():
        for run in ['run1', 'run2']:
            for g in sorted((ROOT / rel / run / 'generations').glob('*.jsonl')):
                if 'groq' in g.stem:
                    continue
                fake = outputs(g)
                key = (run, g.stem, len(fake), hash(tuple(sorted(fake.items()))[:5]))
                if key in done:  # same file re-published under another cohort root
                    continue
                done.add(key)
                a, n = auc(orig, fake)
                rows.append({'cohort': cohort, 'run': run, 'generator': g.stem, 'docs': n, 'auc': a})
                print(cohort, run, g.stem, n, round(a, 4), flush=True)
    (OUT / 'auc.json').write_text(json.dumps(rows, indent=1) + '\n')


if __name__ == '__main__':
    main()
