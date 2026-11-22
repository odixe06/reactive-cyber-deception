"""Audit Kaggle Gemini scoring and publish official baseline/full/ablation views."""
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
METRICS = ['FC', 'CC_bert_text_idx', 'SS_doc']
STEM = 'gemini__gemini-3.5-flash-lite'
ARMS = {'baseline': STEM + '__faithful', 'full': STEM + '__full',
        'without_format': STEM + '__without_format', 'hybrid': STEM + '__hybrid',
        'typed': STEM + '__typed', 'entity_surface': STEM + '__entity_surface', 'control': 'baseline__faker'}
PATHS = {'baseline': 'baseline', 'full': 'full', 'without_format': 'ablation/without_format',
         'hybrid': 'cumulative/hybrid', 'typed': 'cumulative/typed', 'entity_surface': 'cumulative/entity_surface',
         'control': 'controls'}


def main():
    root = ROOT / 'results/official/exp3/gemini_remaining_20261117'
    if (root / 'CURRENT_CLASSIFICATION.json').exists():
        raise RuntimeError('Historical P5 publisher superseded; use experiments.exp3.canonical_publish')
    pulled = ROOT / 'kaggle/out/rcd-exp3-gemini-official-20261118'
    hashes = {}

    def sha(p):
        value = hashlib.sha256(p.read_bytes()).hexdigest()
        hashes[str(p.relative_to(ROOT))] = value
        return value

    derivation = json.loads((root / 'derivation_audit.json').read_text())
    assert all(sha(ROOT / p) == h for p, h in derivation['files'].items())
    manifest = json.loads((root / 'manifest.json').read_text())
    assert all(sha(ROOT / p) == h for p, h in manifest['source_hashes'].items())
    info = json.loads((pulled / 'probe.json').read_text())['info']
    assert info['n_gpus'] == 2 and info['gpus'] == ['Tesla T4 sm_75'] * 2
    log = (pulled / 'probe.log').read_text()
    assert all(f'scored run={run} rc=0 ok=True' in log for run in (1, 2))
    assert 'GUARD stop why=' not in log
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

    runs, quality_rows, scores, catalog = [], [], {}, []
    for run in (1, 2):
        summary_path = pulled / f'run{run}/summary.json'
        summary = json.loads(summary_path.read_text())
        assert summary['corpus_size'] == 1000 and set(summary['models']) == set(ARMS.values())
        assert summary['embedders'] == {'bert': 'bert-base-uncased', 'minilm': 'sentence-transformers/all-MiniLM-L6-v2'}
        sha(summary_path)
        for arm, stem in ARMS.items():
            gen = root / f'run{run}/generations/{stem}.jsonl'
            metric_path = pulled / f'run{run}/metrics/{stem}.csv'
            recs = list(map(json.loads, gen.open()))
            records = {r['doc_id']: r for r in recs if r.get('output') and not r.get('error')}
            values = list(csv.DictReader(metric_path.open()))
            assert len(records) == len(values) == 1000 and set(records) == {v['doc_id'] for v in values} == set(docs)
            assert all(r.get('output') and not r.get('error') for r in records.values())
            assert summary['models'][stem]['n'] == 1000 and summary['models'][stem]['coverage'] == 1
            row = {'arm': arm, 'run': run, 'n_docs': 1000,
                   'source_error_records': sum(bool(r.get('error')) or not r.get('output') for r in recs),
                   'residue_docs': sum(float(v['residue']) > 0 for v in values),
                   'literal_overlap_docs': sum(float(v['leak']) > 0 for v in values)}
            for metric in METRICS:
                nums = [float(v[metric]) for v in values]
                assert all(math.isfinite(v) for v in nums)
                row[metric] = statistics.mean(nums)
                assert abs(row[metric] - summary['models'][stem][metric]['mean']) < 1e-8
            runs.append(row)
            scores[arm, run] = {v['doc_id']: v for v in values}
            if arm in ('full', 'without_format'):
                quality_rows.append({'arm': arm, 'run': run, **quality(records)})
            catalog.append({'arm': arm, 'run': run, 'generation_source': str(gen.relative_to(ROOT)),
                            'generation_sha256': sha(gen), 'metric_source': str(metric_path.relative_to(ROOT)),
                            'metric_sha256': sha(metric_path)})
    # All cells pass before importing scores or making official views.
    for run in (1, 2):
        dest = root / f'run{run}'
        (dest / 'metrics').mkdir(exist_ok=True)
        for p in (pulled / f'run{run}/metrics').glob('*.csv'):
            target = dest / 'metrics' / p.name
            if target.exists():
                assert target.read_bytes() == p.read_bytes()
            else:
                target.write_bytes(p.read_bytes())
        (dest / 'summary.json').write_bytes((pulled / f'run{run}/summary.json').read_bytes())
    for item in catalog:
        dest = root / PATHS[item['arm']] / f"r{item['run']}"
        dest.mkdir(parents=True, exist_ok=True)
        for filename, source in [('generations.jsonl', item['generation_source']), ('metrics.csv', item['metric_source'])]:
            target = dest / filename
            if not target.exists():
                os.link(ROOT / source, target)
            assert sha(target) == sha(ROOT / source)
        (dest / 'selection.json').write_text(json.dumps(item, indent=2) + '\n')
    grouped = []
    for arm in ARMS:
        selected = [r for r in runs if r['arm'] == arm]
        row = {'arm': arm, 'independent_generation_runs': 1 if arm == 'control' else 2, 'docs_per_run': 1000}
        for metric in METRICS:
            nums = [r[metric] for r in selected]
            row[metric + '_mean'] = statistics.mean(nums)
            row[metric + '_sd_between_runs'] = statistics.stdev(nums) if arm != 'control' else None
        grouped.append(row)
    g1 = root / 'run1/generations/baseline__faker.jsonl'
    g2 = root / 'run2/generations/baseline__faker.jsonl'
    assert [r['output'] for r in map(json.loads, g1.open())] == [r['output'] for r in map(json.loads, g2.open())]
    paired = []
    for run in (1, 2):
        for control in ('without_format', 'baseline'):
            paired.append({'comparison': 'full-minus-' + control, 'run': run, **{
                metric: statistics.mean(float(scores['full', run][key][metric]) - float(scores[control, run][key][metric])
                                        for key in docs) for metric in METRICS}})
    for name, rows in [('runs.csv', runs), ('aggregate.csv', grouped), ('paired_ablation.csv', paired)]:
        with (root / name).open('w') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
    sha(Path(__file__)); sha(root / 'derivation_audit.json'); sha(root / 'scoring_launch.json')
    audit = {'time': datetime.now().astimezone().isoformat(), 'status': 'PASS_complete_with_reported_quality_outcomes',
             'selected_run_cells': 14, 'selected_document_observations': 14000, 'fresh_field_inferences': 2000,
             'shared_raw_across_derived_arms': True, 'encoders': summary['embedders'], 'runtime': info,
             'quality': quality_rows, 'sha256': hashes}
    (root / 'audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    (root / 'selection.json').write_text(json.dumps(catalog, indent=2) + '\n')
    lines = ['# Exp3 Gemini — baseline, full, ablation và cumulative', '',
             'Audit PASS: 14ô×1000ID, coverage100%, finite metric/meanCSV khớp summary; cùng Kaggle2T4 runtime/encoder.',
             '2000 lần sinh fields dùng chung5nhánh; baseline faithful và Faker tái sử dụng. 16strictschemafail giữ raw, frozenrepair xử lý; không resample.', '',
             'Bảng: mean ± sampleSD giữa2generation-run means; không coi2000doc là2000replicate. Faker N độc lập1.', '',
             '| Nhánh | FC | CC BERT | SS_doc |', '|---|---:|---:|---:|']
    for row in grouped:
        vals = [f"{row[m + '_mean']:.6f}" + (f" ± {row[m + '_sd_between_runs']:.6f}" if row['arm'] != 'control' else '') for m in METRICS]
        lines.append('| ' + ' | '.join([row['arm'], *vals]) + ' |')
    lines += ['', '## Lỗi output baseline và các nhánh xử lý', '',
              '| Nhánh/run | Tài liệu còn placeholder | Tài liệu trùng literal nhạy cảm gốc | Raw error lịch sử |',
              '|---|---:|---:|---:|']
    for row in runs:
        lines.append(f"| {row['arm']}/r{row['run']} | {row['residue_docs']} | {row['literal_overlap_docs']} | {row['source_error_records']} |")
    lines += ['', 'Literal overlap là phép kiểm chuỗi, không tự chứng minh tiết lộ PII có chủ đích. Baseline r1 giữ một RemoteProtocolError lịch sử và output thành công thay thế; coverage chấm vẫn1000/run.',
              'PHONE/EMAIL entity registry audit dưới đây áp dụng nhánh giữ exact template; chưa có phép so sánh tương đương cho baseline faithful được viết lại tự do. Không suy baseline không collision từ việc không audit được theo template.',
              'Collision/inconsistency full xuất hiện sau format trên canonical parent sạch: regression phương pháp. Chạy lại sampling cùng pipeline không bảo đảm hết; không retry chọn output đẹp, không tự sửa method.',
              '', '## Quality PHONE/EMAIL', '', '| Nhánh/run | Loại | Số entity nguồn | Distinct normalized | Collision groups | Inconsistent entities | Invalid fields |', '|---|---|---:|---:|---:|---:|---:|']
    for row in quality_rows:
        for kind in ('PHONE', 'EMAIL'):
            q = row[kind]
            lines.append('| ' + ' | '.join([f"{row['arm']}/r{row['run']}", kind, *[str(q[k]) for k in ['source_entities', 'distinct_normalized', 'collisions', 'inconsistent_entities', 'invalid_fields']]]) + ' |')
    lines += ['', 'Full/without_format là phép bỏformat khỏifull; hybrid/typed/entity_surface chỉ là cumulative ladder, không full leave-one-out mọi module.',
              'Giữ mọi regressionquality/outcome; không chỉnh method để tăng điểm. Retrospective method: rule đã nhìn corpus trước, không freshholdout; Gemini là model thay thế.',
              'Generation qua nhiều phiên/boot/APIquota, cùng manifest/model/prompt/params; không claim model snapshot bất biến bên phía dịch vụ.',
              'Nguồn/SHA: [audit.json](audit.json), [selection.json](selection.json), [derivation_audit.json](derivation_audit.json), [paired_ablation.csv](paired_ablation.csv).']
    (root / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    print('GEMINI_OFFICIAL_AUDIT_PUBLICATION_COMPLETE', flush=True)
    for row in grouped:
        if row['arm'] in ('baseline', 'full', 'without_format'):
            print(json.dumps(row))
    print(json.dumps(quality_rows))


if __name__ == '__main__':
    main()
