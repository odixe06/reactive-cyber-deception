"""Audit shared Gemini fields and derive frozen Exp3 branches without API calls."""
import hashlib
import json
from collections import Counter
from pathlib import Path

from experiments.exp3.gemini_generate import completed
from rcd.honeydata.entity_repair import EntityRepair
from rcd.honeydata.format_repair import FormatRepair
from rcd.honeydata.processing import field_messages, repair_fields
from rcd.honeydata.sanitize import sanitize

ROOT = Path(__file__).resolve().parents[2]
STEM = 'gemini__gemini-3.5-flash-lite'
ARMS = ['hybrid', 'typed', 'entity_surface', 'without_format', 'full']


def main():
    root = ROOT / 'results/official/exp3/gemini_remaining_20261117'
    if (root / 'CURRENT_CLASSIFICATION.json').exists():
        raise RuntimeError('Historical P5 deriver superseded; use experiments.exp3.canonical_publish for current full')
    manifest = json.loads((root / 'manifest.json').read_text())
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert all(sha(ROOT / p) == h for p, h in manifest['source_hashes'].items())
    docs = {d['doc_id']: d for d in map(json.loads, (ROOT / 'data/corpus/docs_v2.jsonl').open())}
    assert len(docs) == 1000
    audit = {'source_sha_verified': True, 'method': 'unchanged frozen repair functions, one registry per run, sorted IDs',
             'deriver_sha256': sha(Path(__file__)), 'runs': {}, 'files': {}}
    for run in (1, 2):
        raw_path = root / f'raw/run{run}/generations/{STEM}__fields-json.jsonl'
        records = completed(raw_path)
        assert set(records) == set(docs)
        assert len(list(raw_path.open())) == 1000
        audit['files'][str(raw_path.relative_to(ROOT))] = sha(raw_path)
        typed = EntityRepair(registry=False)
        entity = EntityRepair(registry=True, canonical_phone=False)
        canonical = EntityRepair(registry=True, canonical_phone=True)
        formatting = FormatRepair()
        streams = {a: [] for a in ARMS}
        counters = Counter()
        for key in sorted(docs):
            doc, rec = docs[key], records[key]
            template, mapping = sanitize(doc['text'], doc['pii'])
            system, user = field_messages(template, mapping)
            prompt_sha = hashlib.sha256(json.dumps([system, user], ensure_ascii=False).encode()).hexdigest()
            assert prompt_sha == rec['prompt_sha256']
            assert rec['params'] == manifest['params'] and rec['model_version'] == manifest['model']
            counters['strict_schema_errors'] += bool(rec.get('error'))
            counters['finish:' + str(rec.get('finish'))] += 1
            hybrid, hs = repair_fields(rec['raw'], doc, template, mapping, sentence_style=True)
            tv, ts = typed.repair(doc, hybrid)
            ev, es = entity.repair(doc, hybrid)
            cv, cs = canonical.repair(doc, hybrid)
            fv, fs = formatting.repair(doc, cv)
            values = {'hybrid': (hybrid, hs), 'typed': (tv, ts), 'entity_surface': (ev, es),
                      'without_format': (cv, cs), 'full': (fv, fs)}
            for arm, (output, stats) in values.items():
                streams[arm].append({**rec, 'output': output, 'error': None, 'processing_arm': arm,
                                     'processing_stats': stats, 'raw_schema_error': rec.get('error')})
        dest = root / f'run{run}/generations'
        dest.mkdir(parents=True, exist_ok=True)
        for arm, rows in streams.items():
            p = dest / f'{STEM}__{arm}.jsonl'
            data = ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows)
            if p.exists():
                assert p.read_text() == data, f'Derived artifact changed: {p}'
            else:
                p.write_text(data)
            audit['files'][str(p.relative_to(ROOT))] = sha(p)
        # Existing faithful baseline and deterministic Faker are scored in the same runtime.
        for source, name in [
            (ROOT / f'results/official/exp3/v2/run{run}/generations/{STEM}.jsonl', f'{STEM}__faithful'),
            (ROOT / f'results/trial/exp3/format_repair_20261030/run{run}/generations/baseline__faker.jsonl', 'baseline__faker')]:
            target = dest / f'{name}.jsonl'
            if target.exists():
                assert target.read_bytes() == source.read_bytes()
            else:
                target.write_bytes(source.read_bytes())
            audit['files'][str(source.relative_to(ROOT))] = sha(source)
            audit['files'][str(target.relative_to(ROOT))] = sha(target)
        audit['runs'][str(run)] = {'raw_count': len(records), 'counters': dict(counters),
                                   'derived_per_arm': 1000, 'arms': ARMS}
    (root / 'derivation_audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    print('GEMINI_DERIVE_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
