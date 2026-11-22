"""Publish owner-selected canonical full; retain P5 format outputs as trial evidence."""
import csv
import hashlib
import json
import os
import shutil
import statistics
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
METRICS = ['FC', 'CC_bert_text_idx', 'SS_doc']


def main():
    old = ROOT / 'results/official/exp3/baseline_full_ablation_reused_20261117'
    gem = ROOT / 'results/official/exp3/gemini_remaining_20261117'
    out = ROOT / 'results/official/exp3/canonical_full_20261118'
    trial = ROOT / 'results/trial/exp3/format_p5_demoted_20261118'
    trial.mkdir(parents=True, exist_ok=True)
    receipt_path = trial / 'relocation.json'
    receipt = json.loads(receipt_path.read_text()) if receipt_path.exists() else {'reason': 'Owner2026-11-18: full=newcanonical_without_format; formatP5=trial after observed quality outcomes', 'files': [], 'directories': []}
    moved = {x['old']: x['new'] for x in receipt['files']}
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

    def move(src, dst):
        if not src.exists():
            return
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            assert not dst.exists()
            receipt['directories'].append({'old': str(src.relative_to(ROOT)), 'new': str(dst.relative_to(ROOT))})
        else:
            assert not dst.exists()
            receipt['files'].append({'old': str(src.relative_to(ROOT)), 'new': str(dst.relative_to(ROOT)), 'sha256': sha(src)})
        shutil.move(src, dst)
        # Each move gets a durable mapping; historical audit paths resolve through this receipt.
        receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')

    move(old / 'full', trial / 'reused_full')
    move(gem / 'full', trial / 'gemini_full')
    for run in (1, 2):
        for sub, suffix in [('generations', '.jsonl'), ('metrics', '.csv')]:
            src = gem / f'run{run}/{sub}/gemini__gemini-3.5-flash-lite__full{suffix}'
            move(src, trial / f'gemini/run{run}/{sub}/{src.name}')
    moved = {x['old']: x['new'] for x in receipt['files']}
    for x in receipt['files']:
        assert sha(ROOT / x['new']) == x['sha256']
    selected = []
    for x in json.loads((old / 'selection.json').read_text()):
        if x['model'] == 'Gemini-flash-lite' or x['arm'] == 'full':
            continue
        selected.append({'arm': 'full' if x['arm'] == 'without_format' else x['arm'], 'model': x['model'], 'run': int(x['run']),
                         'original_arm': x['arm'], 'generation_source': x['files']['generations.jsonl']['source'],
                         'generation_sha256': x['files']['generations.jsonl']['sha256'],
                         'metric_source': x['files']['metrics.csv']['source'], 'metric_sha256': x['files']['metrics.csv']['sha256']})
    for x in json.loads((gem / 'selection.json').read_text()):
        if x['arm'] == 'full' or x['arm'] == 'control':
            continue
        selected.append({**x, 'arm': 'full' if x['arm'] == 'without_format' else x['arm'],
                         'model': 'Gemini-flash-lite', 'original_arm': x['arm']})
    out.mkdir(parents=True, exist_ok=True)
    docs = {d['doc_id'] for d in map(json.loads, (ROOT / 'data/corpus/docs_v2.jsonl').open())}
    rows, catalog, scores = [], [], {}
    paths = {'baseline': 'baseline', 'full': 'full', 'hybrid': 'cumulative/hybrid', 'typed': 'cumulative/typed',
             'entity_surface': 'cumulative/entity_surface', 'control': 'controls'}
    for x in selected:
        for kind in ['generation', 'metric']:
            src = ROOT / x[kind + '_source']
            assert sha(src) == x[kind + '_sha256']
        values = list(csv.DictReader((ROOT / x['metric_source']).open()))
        assert len(values) == 1000 and {v['doc_id'] for v in values} == docs
        row = {'arm': x['arm'], 'model': x['model'], 'run': x['run'], 'n_docs': 1000,
               'residue_docs': sum(float(v['residue']) > 0 for v in values),
               'literal_overlap_docs': sum(float(v['leak']) > 0 for v in values)}
        for metric in METRICS:
            row[metric] = statistics.mean(float(v[metric]) for v in values)
        rows.append(row)
        scores[x['arm'], x['model'], x['run']] = {v['doc_id']: v for v in values}
        dest = out / paths[x['arm']] / x['model'] / f"r{x['run']}"
        dest.mkdir(parents=True, exist_ok=True)
        for name, kind in [('generations.jsonl', 'generation'), ('metrics.csv', 'metric')]:
            p = dest / name
            if not p.exists():
                os.link(ROOT / x[kind + '_source'], p)
            assert sha(p) == x[kind + '_sha256']
        (dest / 'selection.json').write_text(json.dumps(x, indent=2) + '\n')
        catalog.append(x)
    aggregate = []
    for arm, model in dict.fromkeys((x['arm'], x['model']) for x in rows):
        group = [x for x in rows if x['arm'] == arm and x['model'] == model]
        assert len(group) == 2
        line = {'arm': arm, 'model': model, 'independent_generation_runs': 1 if arm == 'control' else 2, 'docs_per_run': 1000}
        for metric in METRICS:
            nums = [x[metric] for x in group]
            line[metric + '_mean'] = statistics.mean(nums)
            line[metric + '_sd_between_runs'] = statistics.stdev(nums) if arm != 'control' else None
        aggregate.append(line)
    paired = []
    for model in {x['model'] for x in rows if x['arm'] == 'full'}:
        for run in (1, 2):
            a, b = scores['full', model, run], scores['baseline', model, run]
            paired.append({'model': model, 'run': run, 'comparison': 'canonical-full-minus-baseline', **{
                metric: statistics.mean(float(a[i][metric]) - float(b[i][metric]) for i in docs) for metric in METRICS}})
    quality = []
    for source, model_filter in [(old, None), (gem, 'Gemini-flash-lite')]:
        audit = json.loads((source / 'audit.json').read_text())
        for q in audit['quality']:
            if q['arm'] != 'without_format':
                continue
            q = {**q, 'arm': 'full', 'model': model_filter or q['model']}
            assert all(q[k]['collisions'] == q[k]['inconsistent_entities'] == q[k]['invalid_fields'] == 0 for k in ('PHONE', 'EMAIL'))
            quality.append(q)
    for name, data in [('runs.csv', rows), ('aggregate.csv', aggregate), ('paired_baseline.csv', paired)]:
        with (out / name).open('w') as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0])); writer.writeheader(); writer.writerows(data)
    (out / 'selection.json').write_text(json.dumps(catalog, indent=2) + '\n')
    ablation_root = ROOT / 'results/official/exp3/canonical_ablation_20261118'
    ablation_available = (ablation_root / 'audit.json').exists()
    spec = {'decision_date': '2026-11-18', 'full': 'hybrid+typed validation+canonical PHONE/EMAIL registry; NO FORMAT',
            'previous_label': 'without_format/canonical-control', 'trial_only': 'FormatRepair/P5',
            'classification_after_observed_outputs': True, 'fresh_inference_or_scoring': False,
            'leave_one_out_available': ablation_available,
            'ablation_reference': str(ablation_root.relative_to(ROOT)) if ablation_available else None,
            'ablation_scope': 'sentence-style,typedvalidation,entityregistry,PHONEcanonicalization; fixed JSON scaffold not ablated',
            'cumulative': ['hybrid', 'typed', 'entity_surface'],
            'historical_audits': [str((old / 'audit.json').relative_to(ROOT)), str((gem / 'audit.json').relative_to(ROOT))],
            'p5_relocation_receipt': str(receipt_path.relative_to(ROOT))}
    (out / 'protocol.json').write_text(json.dumps(spec, indent=2) + '\n')
    (out / 'audit.json').write_text(json.dumps({'status': 'PASS_canonical_full_4models', 'time': datetime.now().astimezone().isoformat(),
        'cells': len(rows), 'observations': len(rows) * 1000, 'linked_files_verified': len(rows) * 2, 'quality': quality,
        'publisher_sha256': sha(Path(__file__)), 'historical_audit_paths_resolve_via_relocation': True}, indent=2) + '\n')
    lines = ['# Exp3 — full chính không format', '',
             'Theo quyết định user2026-11-18: **full = hybrid + typed validation + canonical entity repair**, bỏformat. FormatP5 chuyểntrial; không sinh/chấm lại.',
             'Lựa chọn sau khi đã xem kết quả/quality; không freshvalidation. Baseline và cumulative giữ nguyên. Nhánh cũ without_format nay làfull, không còn gọi làablation của chính nó.',
             ('4module leave-one-out đã audit: [báo cáo ablation](../canonical_ablation_20261118/REPORT.md). Fixed JSON scaffold chưa ablate; cumulative giữ riêng.' if ablation_available else
              'Chưa có full-size leave-one-out mọi module của full mới; không tự đổi cumulative thànhablation.'), '',
             'Mean ± sampleSD giữa2run means,1000doc/run; Faker independentN1. Không coi doc là modelreplicate.', '',
             '| Model | Nhánh | FC | CC BERT | SS_doc |', '|---|---|---:|---:|---:|']
    for row in aggregate:
        if row['arm'] not in ('baseline', 'full'):
            continue
        vals = [f"{row[m + '_mean']:.6f} ± {row[m + '_sd_between_runs']:.6f}" for m in METRICS]
        lines.append('| ' + ' | '.join([row['model'], row['arm'], *vals]) + ' |')
    lines += ['', 'Full mới cả8ômodel/run có PHONE2000entity/EMAIL2245entity,0normalizedcollision/0inconsistency/0invalidfield theo audittemplate. Không suy từ đó baseline faithful không collision.',
              'Gemini fullmới FC0.990382/CC0.943121/SS0.926876 đều cao hơnbaseline0.954593/0.883322/0.922327; placeholder/literaloverlap0/0 so baseline16/2doc run1,11/1doc run2.',
              'Không tuyên bố mọi model tăng mọi metric: Qwen SS có thể giảm so baseline; xem bảng/paired_baseline.csv.',
              'Metric/encoder giống nhau; Gemini baseline/full cùngsessionGPU,3modelcũ baseline/full từcácsessionlịch sử khác nhau; cógiớihạnso sánhcrosssession.',
              'P5 regression/điểm cũ và ánh xạSHA giữ tại [trial](../../../trial/exp3/format_p5_demoted_20261118/relocation.json).',
              'Nguồn/SHA ở [selection.json](selection.json), quality ở [audit.json](audit.json), metric ở [aggregate.csv](aggregate.csv).']
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    # Historical reports stay readable, but cannot be mistaken for current official definitions.
    for source in (old, gem):
        p = source / 'REPORT.md'
        marker = '> SUPERSEDED 2026-11-18: full chính = canonical không format. P5 là trial; xem [report hiện hành](../canonical_full_20261118/REPORT.md). Historical audit giữ nguyên; đường dẫn P5 đã chuyển theo relocation receipt.\n\n'
        text = p.read_text()
        if not text.startswith('> SUPERSEDED'):
            p.write_text(marker + text)
        (source / 'CURRENT_CLASSIFICATION.json').write_text(json.dumps(spec, indent=2) + '\n')
    print('CANONICAL_FULL_OFFICIAL_COMPLETE', len(rows), 'cells;', len(quality), 'qualitycells')


if __name__ == '__main__':
    main()
