"""Audit KS math and unspecified sampling choices on unchanged PCAPs; never edits primary results."""
from pathlib import Path
from functools import lru_cache
import hashlib
import json
import sys

import numpy as np
import pandas as pd
import scipy
from scipy.stats import ks_2samp

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from rcd.netexp import analyze_exp1_tls as A

OUT = Path(__file__).resolve().parent
N = 500
A.read_flow = lru_cache(maxsize=4)(A.read_flow)
windows, summaries, inputs = [], [], []


def intervals(df, kind, proto):
    if kind != 'bidirectional':
        df = df[df.c2s == A.BULK_FROM_CLIENT[proto]]
    if kind == 'bulk_payload':
        df = df[df.len > 0]
    t = df.t.to_numpy(float)
    return t, t[1:], np.diff(t)


def evaluate(case, role, kind, scheme, pairs, available_pre, available_post):
    rows = []
    for i, (x, y) in enumerate(pairs):
        if len(x) != N or len(y) != N:
            continue
        grid = np.sort(np.concatenate([x, y]))
        manual = np.max(np.abs(np.searchsorted(np.sort(x), grid, side='right') / N -
                               np.searchsorted(np.sort(y), grid, side='right') / N))
        exact = ks_2samp(x, y, alternative='two-sided', method='exact')
        auto = ks_2samp(x, y, alternative='two-sided', method='auto')
        asymp = ks_2samp(x, y, alternative='two-sided', method='asymp')
        assert abs(manual - exact.statistic) < 1e-12
        assert auto.pvalue == exact.pvalue
        row = dict(case=case, role=role, selection=kind, scheme=scheme, window=i,
                   n1=len(x), n2=len(y), D=float(exact.statistic), D_manual=float(manual),
                   p_exact=float(exact.pvalue), p_asymp=float(asymp.pvalue))
        rows.append(row)
    windows.extend(rows)
    ps = [r['p_exact'] for r in rows]
    summaries.append(dict(case=case, role=role, selection=kind, scheme=scheme,
                          available_pre=available_pre, available_post=available_post,
                          n_tests=len(rows), p_min=min(ps) if ps else None,
                          p_median=float(np.median(ps)) if ps else None,
                          failures=sum(p <= .10 for p in ps),
                          all_p_gt_010=bool(ps) and min(ps) > .10,
                          status='computed' if ps else 'insufficient_500_IPIs'))


cases = []
for row in pd.read_csv(ROOT / 'results/trial/exp1_tls/comparison_20261026/summary.csv').to_dict('records'):
    if not row['redirected']:
        continue
    stamp = '20261026' if row['method'] in ['cpu_affinity', 'fq_pacing'] else '20261025'
    folder = ROOT / f"results/trial/exp1_tls/{row['method']}_{stamp}"
    cases.append((row['method'] + '_' + row['proto'], folder / 'redirect' / row['run'],
                  folder / 'control' / row['run'], folder / 'control' / f"{row['proto']}_r2"))
for proto in ['ssh', 'h2', 'mqtt']:
    cases.append(('official_WSL_' + proto, ROOT / f'results/official/exp1_tls/{proto}_r1',
                  ROOT / f'results/official/exp1_tls_ctrl/{proto}_r1', None))

for name, run, control, repeat in cases:
    meta = json.loads((run / 'meta.json').read_text())
    proto = meta['proto']
    df = A.read_flow(run / 'a1.pcap', A.SERVER_PORT[proto])
    ev = pd.read_csv(run / 'controller/events.csv')
    start = float(ev[ev.event == 'handover_start'].t.iloc[0]) - df.t.min()
    done = float(ev[ev.event == 'handover_done'].t.iloc[0]) - df.t.min()
    reference = A.read_flow(control / 'a1.pcap', A.SERVER_PORT[proto]) if (control / 'a1.pcap').exists() else None
    roles = [('redirect', df, run)]
    if repeat is not None and (repeat / 'a1.pcap').exists():
        roles.append(('control_repeat', A.read_flow(repeat / 'a1.pcap', A.SERVER_PORT[proto]), repeat))
    for role, test, source in roles:
        path = source / 'a1.pcap'
        inputs.append(dict(case=name, role=role, file=str(path.relative_to(ROOT)),
                           sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        for kind in ['bulk_all', 'bulk_payload', 'bidirectional']:
            t, right, ipi = intervals(test, kind, proto)
            if reference is not None:
                rt, _, _ = intervals(reference, kind, proto)
                x = np.diff(rt[(rt >= reference.t.min() + done) & (rt <= reference.t.min() + done + 20)])
                y = np.diff(t[(t >= test.t.min() + done) & (t <= test.t.min() + done + 20)])
                count = min(len(x), len(y)) // N
                evaluate(name, role, kind, 'cross_run_20s_chunks',
                         [(x[i*N:(i+1)*N], y[i*N:(i+1)*N]) for i in range(count)], len(x), len(y))
            for boundary, offset in [('handover_start', start), ('handover_done', done)]:
                cut = test.t.min() + offset
                pre = ipi[right < cut]
                post = ipi[(right >= cut) & (right <= cut + 20)]  # includes interval crossing cut
                base = pre[-N:]
                chunks = [post[i*N:(i+1)*N] for i in range(len(post) // N)]
                for suffix, pairs in [
                    ('nearest500', [(base, post[:N])]),
                    ('fixed_pre500_all_post', [(base, c) for c in chunks]),
                    ('adjacent500_all_post', [(base if i == 0 else chunks[i-1], c) for i, c in enumerate(chunks)]),
                ]:
                    evaluate(name, role, kind, boundary + '_' + suffix, pairs, len(pre), len(post))
    print(name, 'audited', flush=True)

pd.DataFrame(windows).to_csv(OUT / 'windows.csv', index=False)
pd.DataFrame(summaries).to_csv(OUT / 'summary.csv', index=False)
(OUT / 'audit.json').write_text(json.dumps(dict(scipy=scipy.__version__, samples_per_test=N,
    D_definition='sup_x |F_n(x)-G_m(x)|; empirical CDF uses right endpoint',
    manual_D_matches_all=True, auto_equals_exact_all=True, inputs=inputs,
    primary_results_unchanged=True, windows=len(windows), schemes=len(summaries)), indent=2))
print('all manual D / auto-vs-exact checks passed;', len(windows), 'tests', flush=True)
