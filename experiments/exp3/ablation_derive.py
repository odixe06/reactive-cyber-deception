"""Paired leave-one-module-out arms of canonical full; shared raw, no new LLM calls."""
import hashlib
import importlib.util
import json
import os
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from rcd.honeydata.entity_repair import EntityRepair
from rcd.honeydata.processing import repair_fields
from rcd.honeydata.sanitize import sanitize

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'results/official/exp3/canonical_ablation_20261118'
ARMS = ['without_sentence_style', 'without_typed_validation', 'without_entity_registry', 'without_phone_normalization']


def frozen_faker_time(stamp):
    reference = datetime.fromisoformat(stamp)

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return reference.astimezone(tz) if tz else reference.astimezone().replace(tzinfo=None)

    return patch('faker.providers.date_time.datetime', Frozen)


def no_typed_validation():
    # Separate module namespace: only the validator hook is disabled; full's module stays untouched.
    path = ROOT / 'rcd/honeydata/entity_repair.py'
    spec = importlib.util.spec_from_file_location('rcd.honeydata._ablation_no_typed_validation', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.valid_field = lambda kind, value: None
    return module.EntityRepair(registry=True, canonical_phone=True)


def records(path):
    result = {}
    for row in map(json.loads, path.open()):
        if row.get('output') and not row.get('error'):
            result[row['doc_id']] = row
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    selected = json.loads((ROOT / 'results/official/exp3/canonical_full_20261118/selection.json').read_text())
    lookup = {(x['model'], x['arm'], x['run']): x for x in selected}
    models = list(dict.fromkeys(x['model'] for x in selected if x['arm'] == 'full'))
    docs = {x['doc_id']: x for x in map(json.loads, (ROOT / 'data/corpus/docs_v2.jsonl').open())}
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    input_hashes, output_hashes, checks = {}, {}, []
    for mi, model in enumerate(models):
        for run in (1, 2):
            src = {}
            for arm in ['hybrid', 'full', 'typed', 'entity_surface', 'baseline']:
                x = lookup[model, arm, run]
                p = ROOT / x['generation_source']
                assert sha(p) == x['generation_sha256']
                input_hashes[str(p.relative_to(ROOT))] = sha(p)
                src[arm] = records(p)
                assert set(src[arm]) == set(docs)
            engines = {'full': EntityRepair(registry=True, canonical_phone=True),
                       'without_sentence_style': EntityRepair(registry=True, canonical_phone=True),
                       'without_typed_validation': no_typed_validation(),
                       'without_entity_registry': EntityRepair(registry=False),
                       'without_phone_normalization': EntityRepair(registry=True, canonical_phone=False)}
            original_full = (ROOT / lookup[model, 'full', run]['generation_source'])
            if model != 'Gemini-flash-lite':
                stem = Path(lookup[model, 'hybrid', run]['generation_source']).stem
                original_full = ROOT / f'results/trial/exp3/entity_normalized_repair_20261027/run{run}/generations/{stem}.jsonl'
            entity_time = datetime.fromtimestamp(original_full.stat().st_mtime).astimezone().isoformat()
            outputs = {a: [] for a in ARMS}
            historical_matches = {'without_entity_registry': 0, 'without_phone_normalization': 0}
            for key in sorted(docs):
                doc, rec = docs[key], src['hybrid'][key]
                assert isinstance(rec.get('raw'), str), (model, run, key, 'raw_missing')
                template, mapping = sanitize(doc['text'], doc['pii'])
                with frozen_faker_time(rec['created_at']):
                    hybrid, _ = repair_fields(rec['raw'], doc, template, mapping, sentence_style=True)
                    plain, _ = repair_fields(rec['raw'], doc, template, mapping, sentence_style=False)
                assert hybrid == rec['output'], (model, run, key, 'hybrid_replay_mismatch')
                with frozen_faker_time(entity_time):
                    full, _ = engines['full'].repair(doc, hybrid)
                assert full == src['full'][key]['output'], (model, run, key, 'full_replay_mismatch')
                for arm in ARMS:
                    with frozen_faker_time(entity_time):
                        value, stats = engines[arm].repair(doc, plain if arm == 'without_sentence_style' else hybrid)
                    if arm == 'without_entity_registry':
                        historical_matches[arm] += value == src['typed'][key]['output']
                    if arm == 'without_phone_normalization':
                        historical_matches[arm] += value == src['entity_surface'][key]['output']
                    outputs[arm].append({**rec, 'output': value, 'error': None, 'processing_arm': arm,
                                         'processing_stats': stats, 'ablation_parent': 'canonical_full'})
            dest = OUT / f'run{run}/generations'
            dest.mkdir(parents=True, exist_ok=True)
            for arm, rows in outputs.items():
                p = dest / f'm{mi}__{arm}.jsonl'
                data = ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in rows)
                if p.exists():
                    assert p.read_text() == data
                else:
                    p.write_text(data)
                output_hashes[str(p.relative_to(ROOT))] = sha(p)
            for arm in ('full', 'baseline'):
                p = dest / f'm{mi}__{arm}.jsonl'
                data = ''.join(json.dumps(src[arm][k], ensure_ascii=False) + '\n' for k in sorted(docs))
                if p.exists():
                    assert p.read_text() == data
                else:
                    p.write_text(data)
                output_hashes[str(p.relative_to(ROOT))] = sha(p)
            control = next(x for x in selected if x['arm'] == 'control' and x['run'] == run)
            p = dest / f'm{mi}__control.jsonl'
            source = ROOT / control['generation_source']
            if not p.exists():
                os.link(source, p)
            assert sha(p) == control['generation_sha256']
            output_hashes[str(p.relative_to(ROOT))] = sha(p)
            checks.append({'model': model, 'prefix': f'm{mi}', 'run': run, 'full_replay_exact_docs': 1000,
                           'hybrid_replay_exact_docs': 1000, 'historical_ablation_matching_docs': historical_matches,
                           'entity_faker_reference': entity_time, 'entity_reference_file': str(original_full.relative_to(ROOT))})
            print(f'ABLATION_DERIVED {model} run{run}', flush=True)
    audit = {'status': 'derived_pending_scoring', 'models': {f'm{i}': model for i, model in enumerate(models)},
             'arms': ARMS, 'checks': checks, 'input_sha256': input_hashes, 'output_sha256': output_hashes,
             'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in [Path(__file__), ROOT / 'rcd/honeydata/processing.py', ROOT / 'rcd/honeydata/entity_repair.py']}}
    (OUT / 'derivation_audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    print('CANONICAL_ABLATION_DERIVE_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
