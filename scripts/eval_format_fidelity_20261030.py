"""Exp3 format fidelity (2026-10-30, metric outside the paper), offline on existing outputs.

Motivation: a char n-gram classifier separates originals from every generator (AUC ~1.0), and its
top features are value formats (+91 phones, EMP-/DOC- IDs, @example domains, 555/123 stereotypes).
Per span type found by regex in originals and fakes: format signature (digit->9, upper->A,
lower->a, runs collapsed); JSD(signature distribution original || fake), base 2, 0 = same formats.
Stereotype rate: share of numeric spans containing 555, 123, 1234, 0000 or a repeated digit run.
"""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial.distance import jensenshannon

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/trial/exp3/detectability_20261030'
SPANS = {'phone': re.compile(r'(?:\+\d{1,3}[\s-]?)?(?:\(\d{2,4}\)[\s-]?)?\d{3,4}[\s.-]?\d{3,4}(?:[\s.-]?\d{2,4})?'),
         'email': re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+'), 'id': re.compile(r'\b[A-Z]{2,5}-\d{2,}(?:-\d+)*\b'),
         'ssn': re.compile(r'\b\d{3}-\d{2}-\d{4}\b')}
STEREO = re.compile(r'555|1234|2345|0000|(\d)\1{3}')
SOURCES = {'faithful_v2': 'results/official/exp3/v2', 'hybrid': 'results/official/exp3/fields_sentence_style',
           'qwen': 'results/official/exp3/qwen3_fields_sentence_style',
           'canonical_entity': 'results/trial/exp3/entity_normalized_repair_20261027'}


def sig(s, kind):
    if kind == 'email':
        return '@' + s.split('@')[1].lower()          # domain is the visible format choice
    s = re.sub(r'\d', '9', re.sub(r'[A-Z]', 'A', re.sub(r'[a-z]', 'a', s)))
    return re.sub(r'(9)\1+|(A)\2+|(a)\3+', lambda m: m.group(0)[0] + '+', s)


def profile(texts):
    out = {}
    for kind, rx in SPANS.items():
        vals = [m.group(0) for t in texts for m in rx.finditer(t)]
        out[kind] = (Counter(sig(v, kind) for v in vals), vals)
    return out


def jsd(a, b):
    keys = sorted(set(a) | set(b))
    p, q = np.array([a[k] for k in keys], float), np.array([b[k] for k in keys], float)
    return float(jensenshannon(p / p.sum(), q / q.sum(), base=2) ** 2) if p.sum() and q.sum() else None


def main():
    orig = [json.loads(line)['text'] for line in (ROOT / 'data/corpus/docs_v2.jsonl').open()]
    po = profile(orig)
    rows, seen = [], set()
    for cohort, rel in SOURCES.items():
        for run in ['run1', 'run2']:
            for g in sorted((ROOT / rel / run / 'generations').glob('*.jsonl')):
                digest = hashlib.sha256(g.read_bytes()).hexdigest()
                if 'groq' in g.stem or digest in seen:  # same file re-published under another cohort
                    continue
                seen.add(digest)
                texts = [r['output'] for r in map(json.loads, g.open()) if r.get('output')]
                pf = profile(texts)
                nums = [v for k in ['phone', 'ssn', 'id'] for v in pf[k][1]]
                row = {'cohort': cohort, 'run': run, 'generator': g.stem, 'docs': len(texts),
                       **{f'jsd_{k}': jsd(po[k][0], pf[k][0]) for k in SPANS},
                       'stereotype_rate': sum(bool(STEREO.search(v)) for v in nums) / max(len(nums), 1),
                       'distinct_phone_ratio': len(set(pf['phone'][1])) / max(len(pf['phone'][1]), 1)}
                rows.append(row)
                print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()}), flush=True)
    onums = [v for k in ['phone', 'ssn', 'id'] for v in po[k][1]]
    ref = {'stereotype_rate_original': sum(bool(STEREO.search(v)) for v in onums) / len(onums),
           'distinct_phone_ratio_original': len(set(po['phone'][1])) / len(po['phone'][1])}
    print(json.dumps(ref))
    (OUT / 'format_fidelity.json').write_text(json.dumps({'reference': ref, 'rows': rows}, indent=1) + '\n')


if __name__ == '__main__':
    main()
