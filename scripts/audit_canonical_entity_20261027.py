"""Audit normalized registry on full frozen corpus; GPU paired scores when available."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

from rcd.honeydata.generate import load_done
from scripts.audit_entity_trials_20261027 import metrics, paired, quality
from scripts.process_entity_trials_20261027 import SOURCES

ROOT = Path('results/trial/exp3/entity_normalized_repair_20261027')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--scores', action='store_true')
    args = ap.parse_args()
    corpus = Path('data/corpus/docs_v2.jsonl')
    docs = {d['doc_id']: d for d in map(json.loads, corpus.open())}
    ids = sorted(docs); holdout = [i for i in ids if int(i[1:]) >= 100]
    assert len(ids) == 1000 and len(holdout) == 900
    output = {'corpus_sha256': hashlib.sha256(corpus.read_bytes()).hexdigest(), 'quality': [], 'paired': [],
        'note': 'PHONE normalized independently of repair implementation; extension retained, no country-code inference. '
                'Unchecked is not valid. Document CIs descriptive/conditional; repeated entities/templates dependent. '
                '900 IDs outside original prompt pilot, registry state shared with first100, not entity-disjoint holdout. '
                'Predecessor full1000 audit informed canonical-key repair; this subset is descriptive validation, not fresh held-out confirmation. '
                'Faker deterministic; generation runs kept separate, no automated promotion.'}
    for run in [1, 2]:
        for model in SOURCES:
            records = load_done(ROOT/f'run{run}/generations/{model}.jsonl')
            assert set(records) == set(ids)
            entry = {'run': run, 'model': model, 'all_fields': quality(docs, records),
                'holdout900': quality({i: docs[i] for i in holdout}, records)}
            output['quality'].append(entry)
            for kind in ['PHONE', 'EMAIL']:
                q = entry['all_fields'][kind]
                assert q.get('invalid', 0) == q.get('unchecked', 0) == 0, (run, model, kind, q)
                assert q['source_entities_with_multiple_outputs'] == 0, (run, model, kind, q)
                assert q['normalized_values_shared_by_different_source_entities'] == 0, (run, model, kind, q)
            if args.scores:
                scored = metrics(ROOT/f'run{run}/metrics/{model}.csv')
                for label in ['hybrid-control', 'entity-control', 'faker']:
                    stem = 'baseline__faker' if label=='faker' else model+'__'+label
                    control = metrics(ROOT/f'run{run}/metrics/{stem}.csv')
                    assert set(scored) == set(control) == set(ids)
                    for split, selected in [('full1000', ids), ('holdout900', holdout)]:
                        output['paired'].append({'run': run, 'model': model, 'vs': label,
                            'split': split, 'metrics': paired(scored, control, selected)})
            print('quality PASS', run, model, 'PHONE', entry['all_fields']['PHONE']['distinct_normalized'], flush=True)
    target = ROOT/('quality_scored_audit.json' if args.scores else 'quality_audit.json')
    target.write_text(json.dumps(output, indent=2)+'\n')
    shutil.copyfile(__file__, ROOT/'source'/Path(__file__).name)


if __name__ == '__main__': main()
