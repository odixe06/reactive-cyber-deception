"""Offline audit of frozen full campaign; never modifies measurement source/raw."""
import collections
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy import stats

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from experiments.exp1_spe import ks
from experiments.exp1_spe.full_analysis import complete_runs

BASE = ROOT / 'results/official/exp1_spe'
ROOTS = [BASE / name for name in ('full_ablation_kernel43_3600_20261114', 'full_ablation_resume4_kernel43_3600_20261114', 'full_ablation_resume10_kernel43_3600_20261114')]
OUT = ROOTS[-1] / 'analysis'
errors = []
checks = collections.Counter()

def check(ok, label):
    checks[label] += 1
    if not ok:
        errors.append(label)

def read(p):
    return json.loads(p.read_text())

def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=1, default=str))

manifests = [read(r / 'manifest.json') for r in ROOTS]
reference = manifests[0]
for r, m in zip(ROOTS, manifests):
    for key in ('source_hashes', 'images', 'protocol', 'kernel', 'python'):
        check(m[key] == reference[key], f'cross_root_{key}')
    a, b = dict(m['resource_profile']), dict(reference['resource_profile'])
    ai, bi = a.pop('irq_affinity'), b.pop('irq_affinity')
    check(a == b, 'cross_boot_resource_profile_except_irq_numbers')
    check(collections.Counter(ai.values()) == collections.Counter(bi.values()), 'cross_boot_irq_affinity_distribution')
    for name, expected in m['source_hashes'].items():
        check(sha(r / 'source' / name) == expected, 'frozen_source_sha')
        check(sha(ROOT / name) == expected, 'current_source_sha')

runs = complete_runs(ROOTS)
check(len(runs) == 320, 'pair_count_320')
selected_hashes = {}
for (block, workload, branch), pair in sorted(runs.items()):
    for arm, run in zip(('redirect', 'control'), pair):
        root = next(r for r in ROOTS if run.is_relative_to(r))
        admission = root / 'admission' / f'b{block:02d}_{workload}_{branch}_{arm}'
        policy = read(root / 'host_policy_campaign_start.json')
        for suffix in ('before_workload', 'after_workload'):
            check(read(admission / f'host_policy_{suffix}.json') == policy, 'per_run_host_policy')
            budget = read(admission / f'background_budget_{suffix}.json')
            ref_budget = read(root / 'background_budget_campaign_start.json')
            for key in ('cpu_max', 'cpus', 'io_max'):
                check(budget[key] == ref_budget[key], f'background_{key}')
        check(read(admission / 'cpu_lock.json') == read(root / 'cpu_lock.json'), 'within_boot_cpu_irq_lock')
        invocation = run / 'invocation.json' if workload == 'a_suite' else admission / 'invocation.json'
        check(read(invocation)['exit_code'] == 0, 'invocation_exit_zero')
        for name in ('meta.json', 'a1.pcap', 'controller/events.csv', 'startup.json'):
            check((run / name).is_file() and (run / name).stat().st_size > 0, 'core_artifact_nonempty')
        for path in sorted(run.rglob('*')):
            if path.is_file():
                selected_hashes[str(path.relative_to(ROOT))] = sha(path)
    if block % 5 == 0:
        print('HASH', block, workload, branch, flush=True)
write('selected_raw_sha256.json', selected_hashes)
# Roots 1/2 interrupted before final digest manifest: new hashes establish present
# inventory only, not proof against changes before this audit. Root3 has original SHA.
original = read(ROOTS[-1] / 'artifact_hashes.json')
for name, expected in original.items():
    p = ROOTS[-1] / name
    actual = selected_hashes.get(str(p.relative_to(ROOT)))
    check((actual if actual is not None else sha(p)) == expected, 'root3_original_artifact_sha')
analysis = read(OUT / 'analysis.json')
for cell, summary in analysis['summary'].items():
    values = [v for k, v in analysis['pairs'].items() if '/'.join(k.split('/')[1:]) == cell]
    check(len(values) == summary['n'], 'summary_N')
    check(sum(v['functional_pass'] for v in values) == summary['functional_pass'], 'summary_functional')
    if 'candidate_pass' in summary:
        check(sum(v['candidate_pass'] for v in values) == summary['candidate_pass'], 'summary_candidate')
    for field in ('d_rtt_ms', 'd_th_pct', 'gap_delta_ms'):
        xs = [v.get('gap', {}).get('delta_ms') if field == 'gap_delta_ms' else v.get(field) for v in values]
        xs = [x for x in xs if x is not None and np.isfinite(x)]
        if len(xs) < 2:
            continue
        s = summary[field]
        check(bool(np.isclose(np.mean(xs), s['mean'])), 'summary_mean')
        check(bool(np.isclose(np.std(xs, ddof=1), s['sd'])), 'summary_sample_sd')
        half = stats.t.ppf(.975, len(xs)-1)*np.std(xs, ddof=1)/np.sqrt(len(xs))
        check(bool(np.allclose([np.mean(xs)-half, np.mean(xs)+half], s['ci95'])), 'summary_t_CI')
write('raw_numeric_audit.json', {'checks': checks, 'errors': errors, 'selected_pairs': len(runs), 'selected_files_hashed': len(selected_hashes), 'original_root3_hashes': len(original), 'root12_original_digest_missing': True, 'cross_boot_limit': 'IRQ affinity distributions match; device identity not established; within-boot snapshots exact', 'status': 'PASS' if not errors else 'FAIL'})
assert not errors, errors[:20]
print('RAW_NUMERIC_AUDIT_PASS', flush=True)
# Same frozen KS functions/protocol, explicitly selected complete-block pairs.
ks_result = {}
for workload in ('primary_ssh', 'primary_h2', 'primary_mqtt'):
    proto = workload.removeprefix('primary_')
    for branch in ('full', 'noO', 'noD', 'noA'):
        selected = [(key, pair) for key, pair in sorted(runs.items()) if key[1:] == (workload, branch)]
        controls, scores, offsets, reference_ps = [], [], [], []
        for key, (red, ctl) in selected:
            rt, r0, res = ks.bulk_ticks(red, proto)
            ct, c0, cres = ks.bulk_ticks(ctl, proto)
            assert res == cres
            done = round(ks.handover_done(red) * res)
            offset = done-r0
            score = ks.ks_pair(ks.first_ipi(rt, done), ks.first_ipi(ct, c0+offset))
            scores.append(score['d']); reference_ps.append(score['p'])
            offsets.append(round(offset/res, 3))
            controls.append((ct, c0))
        result = {'blocks': [key[0] for key, _ in selected], 'd': scores, 'scipy_p_reference': reference_ps, 'offset_s': offsets}
        if len(scores) < ks.MIN_CONTROLS or any(d is None for d in scores):
            result['verdict'] = 'N/A'
        else:
            nulls = [ks.control_null(controls, round(offset*res), i) for i, offset in enumerate(offsets)]
            result.update(ks.detection_report(scores, nulls))
        ks_result[f'{workload}/{branch}'] = result
        write('ks_combined.json', ks_result)
        print('KS', workload, branch, result.get('detection_rate'), flush=True)
print('FULL_POST_AUDIT_COMPLETE', flush=True)
