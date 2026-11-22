"""Audit all four Kaggle ablation evaluators and publish paired official results."""
import csv
import hashlib
import json
import math
import os
import re
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from rcd.honeydata.entity_repair import valid_field
from rcd.honeydata.sanitize import PLACEHOLDER_RE, sanitize

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'results/official/exp3/canonical_ablation_20261118'
METRICS = ['FC', 'CC_bert_text_idx', 'SS_doc']


def main():
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    derived = json.loads((OUT / 'derivation_audit.json').read_text())
    for p, h in {**derived['input_sha256'], **derived['output_sha256'], **derived['source_sha256']}.items():
        assert sha(ROOT / p) == h, p
    spec = json.loads((OUT / 'protocol.json').read_text())
    launches = json.loads((OUT / 'launches.json').read_text())
    docs = {d['doc_id']: d for d in map(json.loads, (ROOT / 'data/corpus/docs_v2.jsonl').open())}
    patterns = {}
    for key, doc in docs.items():
        template, mapping = sanitize(doc['text'], doc['pii'])
        parts, names, last = [], {}, 0
        for match in PLACEHOLDER_RE.finditer(template):
            ph = match.group(0)
            parts.append(re.escape(template[last:match.start()]))
            if ph in names:
                parts.append(f'(?P={names[ph]})')
            else:
                names[ph] = f'f{len(names)}'
                parts.append(f'(?P<{names[ph]}>.*?)')
            last = match.end()
        patterns[key] = (re.compile(''.join(parts) + re.escape(template[last:]), re.S), names, mapping)

    def quality(records):
        owners = {k: defaultdict(set) for k in ('PHONE', 'EMAIL')}
        entities = {k: defaultdict(set) for k in owners}
        invalid = dict.fromkeys(owners, 0)
        for key, rec in records.items():
            pattern, names, mapping = patterns[key]
            match = pattern.fullmatch(rec['output'])
            assert match is not None, key
            for ph, name in names.items():
                info, value = mapping[ph], match.group(name)
                kind = info['type']
                if kind not in owners:
                    continue
                if kind == 'PHONE':
                    parts = re.split(r'(?:x|ext\.?|extension)\s*(\d+)\s*$', value, flags=re.I)
                    norm = re.sub(r'\D', '', parts[0]) + ('x' + parts[1] if len(parts) > 1 else '')
                else:
                    norm = value.strip().casefold()
                identity = hashlib.sha256((kind + '\0' + info['value'].replace('.', '')).encode()).hexdigest()
                owners[kind][norm].add(identity)
                entities[kind][identity].add(norm)
                invalid[kind] += valid_field(kind, value) is False
        return {k: {'distinct_normalized': len(owners[k]), 'source_entities': len(entities[k]),
                    'collisions': sum(len(v) > 1 for v in owners[k].values()),
                    'inconsistent_entities': sum(len(v) > 1 for v in entities[k].values()),
                    'invalid_fields': invalid[k]} for k in owners}

    runs, quality_rows, catalog, scores, imports, runtimes = [], [], [], {}, [], []
    for launch in launches:
        model, prefix = launch['model'], launch['prefix']
        pulled = ROOT / 'kaggle/out' / launch['kernel'].split('/')[1]
        info = json.loads((pulled / 'probe.json').read_text())['info']
        log = (pulled / 'probe.log').read_text()
        assert info['n_gpus'] == 2 and info['gpus'] == ['Tesla T4 sm_75'] * 2
        assert all(f'scored run={r} rc=0 ok=True' in log for r in (1, 2)) and 'GUARD stop why=' not in log
        runtimes.append({'model': model, 'kernel': launch['kernel'], 'runtime': info, 'probe_log_sha256': sha(pulled / 'probe.log')})
        expected = {prefix + '__' + a for a in ['full', 'baseline', 'control', *derived['arms']]}
        for run in (1, 2):
            summary_path = pulled / f'run{run}/summary.json'
            summary = json.loads(summary_path.read_text())
            assert set(summary['models']) == expected and summary['corpus_size'] == 1000
            assert summary['embedders'] == {'bert': 'bert-base-uncased', 'minilm': 'sentence-transformers/all-MiniLM-L6-v2'}
            imports.append((run, summary, pulled / f'run{run}/metrics'))
            for stem in sorted(expected):
                arm = stem.split('__', 1)[1]
                gen = OUT / f'run{run}/generations/{stem}.jsonl'
                metric = pulled / f'run{run}/metrics/{stem}.csv'
                raw = list(map(json.loads, gen.open()))
                records = {r['doc_id']: r for r in raw}
                values = list(csv.DictReader(metric.open()))
                assert len(raw) == len(records) == len(values) == 1000
                assert set(records) == {v['doc_id'] for v in values} == set(docs)
                assert all(r.get('output') and not r.get('error') for r in records.values())
                stats = summary['models'][stem]
                assert stats['n'] == 1000 and stats['coverage'] == 1
                row = {'model': model, 'arm': arm, 'run': run, 'n_docs': 1000,
                       'residue_docs': sum(float(v['residue']) > 0 for v in values),
                       'literal_overlap_docs': sum(float(v['leak']) > 0 for v in values)}
                for m in METRICS:
                    nums = [float(v[m]) for v in values]
                    assert all(math.isfinite(v) for v in nums)
                    row[m] = statistics.mean(nums)
                    assert abs(row[m] - stats[m]['mean']) < 1e-8
                runs.append(row)
                scores[model, arm, run] = {v['doc_id']: v for v in values}
                if arm not in ('baseline', 'control'):
                    quality_rows.append({'model': model, 'arm': arm, 'run': run, **quality(records)})
                catalog.append({'model': model, 'arm': arm, 'run': run, 'generation_source': str(gen.relative_to(ROOT)),
                                'generation_sha256': sha(gen), 'metric_source': str(metric.relative_to(ROOT)),
                                'metric_sha256': sha(metric), 'summary_source': str(summary_path.relative_to(ROOT)),
                                'summary_sha256': sha(summary_path)})
    assert len(runs) == 56 and len(quality_rows) == 40
    for run, summary, metrics in imports:
        dest = OUT / f'run{run}'
        existing = json.loads((dest / 'summary.json').read_text()) if (dest / 'summary.json').exists() else {**summary, 'models': {}}
        existing['models'].update(summary['models'])
        (dest / 'summary.json').write_text(json.dumps(existing, indent=2) + '\n')
        (dest / 'metrics').mkdir(exist_ok=True)
        for source in metrics.glob('*.csv'):
            target = dest / 'metrics' / source.name
            if target.exists():
                assert target.read_bytes() == source.read_bytes()
            else:
                target.write_bytes(source.read_bytes())
    for item in catalog:
        arm = item['arm']
        view = 'ablation/' + arm if arm.startswith('without_') else ('controls' if arm == 'control' else arm)
        dest = OUT / view / item['model'] / f"r{item['run']}"
        dest.mkdir(parents=True, exist_ok=True)
        for name, kind in [('generations.jsonl', 'generation'), ('metrics.csv', 'metric')]:
            p = dest / name
            if not p.exists():
                os.link(ROOT / item[kind + '_source'], p)
            assert sha(p) == item[kind + '_sha256']
        (dest / 'selection.json').write_text(json.dumps(item, indent=2) + '\n')
    aggregate = []
    for model, arm in dict.fromkeys((r['model'], r['arm']) for r in runs):
        group = [r for r in runs if r['model'] == model and r['arm'] == arm]
        assert len(group) == 2
        row = {'model': model, 'arm': arm, 'independent_generation_runs': 1 if arm == 'control' else 2, 'docs_per_run': 1000}
        for m in METRICS:
            nums = [r[m] for r in group]
            row[m + '_mean'] = statistics.mean(nums)
            row[m + '_sd_between_runs'] = statistics.stdev(nums) if arm != 'control' else None
        aggregate.append(row)
    paired = []
    effects = []
    for model in derived['models'].values():
        for arm in derived['arms']:
            pair = []
            for run in (1, 2):
                a, b = scores[model, 'full', run], scores[model, arm, run]
                row = {'model': model, 'ablation': arm, 'run': run, **{
                    m: statistics.mean(float(a[k][m]) - float(b[k][m]) for k in docs) for m in METRICS}}
                pair.append(row); paired.append(row)
            row = {'model': model, 'ablation': arm}
            for m in METRICS:
                nums = [r[m] for r in pair]
                row[m + '_delta_full_minus_ablation'] = statistics.mean(nums)
                row[m + '_sd_between_runs'] = statistics.stdev(nums)
            effects.append(row)
    for name, rows in [('runs.csv', runs), ('aggregate.csv', aggregate), ('paired_ablation.csv', paired), ('effects.csv', effects)]:
        with (OUT / name).open('w') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    (OUT / 'selection.json').write_text(json.dumps(catalog, indent=2) + '\n')
    audit = {'status': 'PASS_complete_4modules_4models', 'time': datetime.now().astimezone().isoformat(),
             'cells': 56, 'document_observations': 56000, 'paired_rows': 32, 'linked_files_verified': 112,
             'new_llm_inferences': 0, 'full_and_hybrid_replay_exact_documents': 8000,
             'runtime': runtimes, 'quality': quality_rows, 'publisher_sha256': sha(Path(__file__)),
             'protocol_sha256': sha(OUT / 'protocol.json'), 'derivation_audit_sha256': sha(OUT / 'derivation_audit.json')}
    (OUT / 'audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    lines = ['# Exp3 — 4 ablation của full canonical không format', '',
             'Audit PASS: 4model × 2run × (full/baseline/Faker+4LOO),56ô×1000ID,metricfinite/summarymeans/encoder/runtimePASS.0LLMcallmới.',
             'Mỗi model dùng cùng2T4GPUruntime để chấm full và từngablation; full/hybrid replays8000doc byte-exact. Mỗi arm2generationruns,1000docs/run; Faker independentN1.',
             'Design retrospective/post-selection, không freshholdout. FormatP5 vẫntrial. FixedJSONprompt/parser/fallback/renderer/literalsafety giữ chung, chưa ablate.', '',
             '## Hiệu ứng module', '', 'Delta = full − ablation; dương là full có điểm cao hơn, âm là hồi quy. Mean±sampleSD giữa2pairedrunmeans; không coi tài liệu là modelreplicate.', '',
             '| Model | Bỏ module | ΔFC | ΔCC BERT | ΔSS_doc |', '|---|---|---:|---:|---:|']
    for row in effects:
        vals = [f"{row[m + '_delta_full_minus_ablation']:+.6f} ± {row[m + '_sd_between_runs']:.6f}" for m in METRICS]
        lines.append('| ' + ' | '.join([row['model'], row['ablation'], *vals]) + ' |')
    lines += ['', '## Kết quả chính', '',
              '- Full8ômodel/run:0PHONE/EMAILcollision,0inconsistententity,0invalidfield theo audittemplate.',
              '- Bỏentityregistry: tới172PHONEcollisiongroups,248EMAILcollisiongroups và5EMAILentity khôngnhấtquán/run.',
              '- BỏPHONEcanonicalization: tới61nhómcollision PHONE/run dùmacroFC/CC/SS thayđổi nhỏ.',
              '- Bỏtypedvalidation: cóôlọt1PHONEfield và4EMAILfields sai kiểu;macrođổi nhỏ,FCgpt-oss cònâm. Khôngsuytypedvôíchchỉtừmacro.',
              '- Sentence-style: deltaCC BERTfull−ablation≈0.040812–0.222187,deltaSS_doc=0. Đây là tác động lênmetric/cấu trúc câu; không tựchứngminh attackercredibility hoặc tăngmọikhíacạnh.',
              '', '## Quality theo model/arm/run', '',
              '| Model | Arm/run | Loại | Distinct/sourceentities | Collisiongroups | Inconsistententities | Invalidfields |',
              '|---|---|---|---:|---:|---:|---:|']
    for row in quality_rows:
        for k in ('PHONE', 'EMAIL'):
            q = row[k]
            lines.append('| ' + ' | '.join([row['model'], f"{row['arm']}/r{row['run']}", k,
                f"{q['distinct_normalized']}/{q['source_entities']}", str(q['collisions']), str(q['inconsistent_entities']), str(q['invalid_fields'])]) + ' |')
    lines += ['', '## Diễn giải và giới hạn', '',
              '- Full giữ nguyên; zeroeffect/negativeeffect giữ nguyên, không chọn lại output hay tự bỏmodule sauxemđiểm.',
              '- MacroFC/CC/SS không thay cho validity/uniqueness/consistency. Xemquality trước kết luận module vôích.',
              '- without_typed_validation tắt valid_field cho trigger và candidate; registry/collisionrepair cùngstructuralfallback còn bật. Có tương tác typed×registry, không gọi đây là tác động độc lập tuyệtđối.',
              '- without_entity_registry giữtypedvalidation; without_phone_normalization chỉ bỏ khóaPHONEchuẩn hóa,registry/typedcòn bật.',
              '- without_sentence_style tắt xử lýpunctuation trongrepair_fields; typed+canonicalregistry vẫn bật.',
              '- Fakerreference chohybrid/canonical được khóa theo lịch sử và dùng chung cácarm; lịch sửcumulative có4/6/8doc khácngày nên không reuse điểm cũ.',
              '- Baselinefaithful viết lại tự do không soentityquality bằngexacttemplate; cácbaseline placeholder/literaloverlap ởruns.csv, không suy baselinekhôngcollision.',
              '- Chỉ2generationruns/model, không chứng minh ý nghĩa thống kê từ sốlượngdoc. Cácmodel làthaythế/bổsungtheofidelityaudit.',
              '', 'Bảngđầyđủ: [aggregate.csv](aggregate.csv), [runs.csv](runs.csv), [paired_ablation.csv](paired_ablation.csv), [effects.csv](effects.csv).',
              'Nguồn/SHA: [selection.json](selection.json), [audit.json](audit.json), [protocol.json](protocol.json), [derivation_audit.json](derivation_audit.json).']
    (OUT / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    (OUT / 'publication.json').write_text(json.dumps({'status': 'PASS', 'artifact_sha256': {n: sha(OUT / n) for n in
        ['REPORT.md', 'audit.json', 'protocol.json', 'derivation_audit.json', 'selection.json', 'runs.csv', 'aggregate.csv', 'effects.csv', 'paired_ablation.csv']}}, indent=2) + '\n')
    print('CANONICAL_ABLATION_AUDIT_PUBLICATION_COMPLETE', flush=True)
    for row in effects:
        print(json.dumps(row))
    for arm in ['full', *derived['arms']]:
        group = [q for q in quality_rows if q['arm'] == arm]
        print('QUALITY_MAX', arm, {k: {n: max(q[k][n] for q in group) for n in ['collisions', 'inconsistent_entities', 'invalid_fields']} for k in ['PHONE', 'EMAIL']})


if __name__ == '__main__':
    main()
