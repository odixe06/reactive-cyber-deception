"""Quality/paired-score audit, using frozen outputs and GPU scores; no local encoders."""
import csv
import hashlib
import json
import math
import re
import shutil
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from rcd.honeydata.entity_repair import extract_values, valid_field
from rcd.honeydata.generate import load_done
from rcd.honeydata.sanitize import sanitize
from scripts.audits.process_entity_trials_20261027 import SOURCES

BASE = Path('results/trial/exp3')
CENTRAL = BASE/'quality_eval_20261027'


def normalized(kind, value):
    if kind == 'PHONE':
        pieces = re.split(r'(?:x|ext\.?|extension)\s*(\d+)\s*$', value, flags=re.I)
        return re.sub(r'\D', '', pieces[0]) + ('x'+pieces[1] if len(pieces)>1 else '')
    return value.strip().casefold()


def quality(docs, records):
    counts = defaultdict(Counter)
    surface = defaultdict(set)
    semantic = defaultdict(set)
    source_outputs = defaultdict(lambda: defaultdict(set))
    output_sources = defaultdict(lambda: defaultdict(set))
    for identifier, doc in docs.items():
        template, mapping = sanitize(doc['text'], doc['pii'])
        values = extract_values(template, records[identifier]['output'])
        for ph, value in values.items():
            info = mapping[ph]; kind = info['type']
            checked = valid_field(kind, value)
            counts[kind]['fields'] += 1
            counts[kind]['valid' if checked is True else 'invalid' if checked is False else 'unchecked'] += 1
            surface[kind].add(value.strip().casefold())
            norm = normalized(kind, value)
            semantic[kind].add(norm)
            identity = hashlib.sha256((kind+'\0'+info['value'].replace('.', '')).encode()).hexdigest()
            source_outputs[kind][identity].add(norm)
            output_sources[kind][norm].add(identity)
    result = {}
    for kind, totals in counts.items():
        result[kind] = {**dict(totals), 'distinct_surface': len(surface[kind]),
            'distinct_normalized': len(semantic[kind]), 'source_entities': len(source_outputs[kind]),
            'source_entities_with_multiple_outputs': sum(len(v)>1 for v in source_outputs[kind].values()),
            'normalized_values_shared_by_different_source_entities': sum(len(v)>1 for v in output_sources[kind].values())}
    return result


def metrics(path):
    rows = {r['doc_id']: r for r in csv.DictReader(path.open())}
    assert len(rows) == 1000, path
    return rows


def paired(a, b, ids):
    result = {}
    for metric in ['FC', 'CC_bert_text_idx', 'SS_doc']:
        delta = [float(a[i][metric])-float(b[i][metric]) for i in ids]
        mean = statistics.mean(delta)
        half = 1.96*statistics.stdev(delta)/math.sqrt(len(delta))
        result[metric] = {'n_docs': len(delta), 'mean_delta': mean, 'ci95_doc_normal': [mean-half, mean+half],
            'positive_docs': sum(v>0 for v in delta), 'negative_docs': sum(v<0 for v in delta)}
    return result


def main():
    corpus = Path('data/corpus/docs_v2.jsonl')
    docs = {r['doc_id']: r for r in map(json.loads, corpus.open())}
    ids = sorted(docs); holdout = [i for i in ids if int(i[1:])>=100]
    assert len(ids)==1000 and len(holdout)==900
    output = {'corpus_sha256': hashlib.sha256(corpus.read_bytes()).hexdigest(), 'quality': [], 'paired': [],
        'uncertainty_note': 'Paired document intervals are conditional descriptive normal approximations; repeated templates/entities may be dependent. Two generation runs are reported separately, not 2000 independent model replications. Faker is deterministic. No population/model-level significance claim.',
        'normalization_note': 'PHONE strips formatting, retains extension; no country-code inference. Source identity matches repair dot-stripped key. Unchecked types/formats are not counted valid.'}
    for run in [1, 2]:
        summary = json.loads((CENTRAL/f'run{run}/summary.json').read_text())
        faker = metrics(CENTRAL/f'run{run}/metrics/baseline__faker.csv')
        for mode in ['typed', 'entity']:
            root = BASE/f'{mode}_repair_20261027'; dest = root/f'run{run}'
            (dest/'metrics').mkdir(exist_ok=True)
            local_summary = {**summary, 'models': {}}
            for model in SOURCES:
                name = f'{model}__{mode}'; control = f'{model}__hybrid_control'
                derived = metrics(CENTRAL/f'run{run}/metrics/{name}.csv')
                original = metrics(CENTRAL/f'run{run}/metrics/{control}.csv')
                assert set(derived)==set(original)==set(ids)
                for split, subset in [('full1000', ids), ('holdout900', holdout)]:
                    output['paired'].append({'run': run, 'model': model, 'mode': mode, 'split': split,
                        'vs_hybrid': paired(derived, original, subset), 'vs_faker': paired(derived, faker, subset)})
                for label, records in [('derived', load_done(dest/f'generations/{model}.jsonl')),
                                       ('hybrid', load_done(dest/f'generations/{model}__hybrid-control.jsonl'))]:
                    assert set(records)==set(ids)
                    output['quality'].append({'run': run, 'model': model, 'mode': mode, 'arm': label,
                        'all_fields': quality(docs, records),
                        'holdout900': quality({i: docs[i] for i in holdout}, records)})
                for src, target in [(name, model), (control, model+'__hybrid-control')]:
                    shutil.copyfile(CENTRAL/f'run{run}/metrics/{src}.csv', dest/f'metrics/{target}.csv')
                    local_summary['models'][target] = summary['models'][src]
            shutil.copyfile(CENTRAL/f'run{run}/metrics/baseline__faker.csv', dest/'metrics/baseline__faker.csv')
            local_summary['models']['baseline__faker'] = summary['models']['baseline__faker']
            (dest/'summary.json').write_text(json.dumps(local_summary, indent=2)+'\n')
        faker_records = load_done(BASE/f'typed_repair_20261027/run{run}/generations/baseline__faker.jsonl')
        output['quality'].append({'run': run, 'model': 'baseline__faker', 'mode': 'control', 'arm': 'faker',
            'all_fields': quality(docs, faker_records), 'holdout900': quality({i: docs[i] for i in holdout}, faker_records)})
        print('audited run', run, flush=True)
    (CENTRAL/'quality_audit.json').write_text(json.dumps(output, indent=2)+'\n')
    shutil.copyfile(__file__, CENTRAL/'source'/Path(__file__).name)
    print('all coverage/quality/paired checks complete; no automatic promotion', flush=True)


if __name__ == '__main__':
    main()
