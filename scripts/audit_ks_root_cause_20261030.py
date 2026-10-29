"""KS root cause audit on the fresh H2 cohort (2026-10-30), offline, no new network runs.

Questions, fixed before looking at new numbers:
  Q1 lag curve: within one no-event flow, does the 500-IPI KS rejection rate grow with the
     time separation of the two blocks (local stationarity vs regime drift)?
  Q2 locus: is the non-stationarity present at the frontend tap or added on the path to the
     Attacker (same packets matched by seq/len, delay a1 - front)?
  Q3 mechanism: which block features (mean IPI, back-to-back share, gap share, path jitter)
     explain D between blocks?
  Q4 multiple testing: expected P(all K windows p>.10) from the per-window rejection rate.
Diagnostics only: primary KS definition, thresholds and official results are unchanged.
"""
import csv
import hashlib
import json
import warnings
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp, spearmanr

from rcd.netexp.analyze_exp1_tls import read_flow
from scripts.run_h2_calibration_20261027 import ARMS, OUT as SRC

OUT = Path('results/trial/exp1_tls/ks_root_cause_20261030')
N = 500
LAGS = [1, 2, 3, 5, 8, 13, 21, 34, 55, 89]
SKIP_S, HORIZON_S = 5.0, 40.0  # skip slow start; stop before the ~42 s request-budget RST


def bulk(path, tap):
    flow = read_flow(path / f'{tap}.pcap', 8443)
    origin = float(read_flow(path / 'a1.pcap', 8443).t.min())
    b = flow[(~flow.c2s) & (flow.len > 0)]
    keep = (b.t >= origin + SKIP_S) & (b.t <= origin + HORIZON_S)
    return b[keep].reset_index(drop=True), flow.attrs['timestamp_resolution'], origin


def p_of(a, b):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return float(ks_2samp(a, b, method='auto').pvalue), float(ks_2samp(a, b).statistic)


def features(x, res):
    us = x * 1e6 / res
    return {'mean_us': float(us.mean()), 'b2b': float(np.mean(us < 150)),
            'gap1ms': float(np.mean(us > 1000)), 'p90_us': float(np.percentile(us, 90))}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lag_rows, pair_rows, path_rows, flows = [], [], [], {}
    hashes = {}
    for arm in ARMS:
        for idx in range(1, 7):
            path = SRC / arm / f'control/h2_r{idx}'
            for tap in ['a1', 'front']:
                df, res, origin = bulk(path, tap)
                with (path / f'{tap}.pcap').open('rb') as fh:
                    hashes[str(path / f'{tap}.pcap')] = hashlib.file_digest(fh, 'sha256').hexdigest()
                ipi = np.diff(df.t_ticks.to_numpy(np.int64))
                blocks = [ipi[i:i + N] for i in range(0, len(ipi) - N + 1, N)]
                flows[(arm, idx, tap)] = blocks
                feats = [features(b, res) for b in blocks]
                block_s = float(np.mean([b.sum() for b in blocks]) / res)
                for lag in LAGS:
                    for i in range(0, len(blocks) - lag):
                        p, d = p_of(blocks[i], blocks[i + lag])
                        f, g = feats[i], feats[i + lag]
                        lag_rows.append({'arm': arm, 'flow': idx, 'tap': tap, 'lag_blocks': lag,
                                         'lag_s': lag * block_s, 'i': i, 'D': d, 'p': p,
                                         'dlog_mean': abs(np.log(f['mean_us'] / g['mean_us'])),
                                         'd_b2b': abs(f['b2b'] - g['b2b']), 'd_gap': abs(f['gap1ms'] - g['gap1ms']),
                                         'p_scaled': p_of(blocks[i] / blocks[i].mean(),
                                                          blocks[i + lag] / blocks[i + lag].mean())[0]})
            # Q2: same packets at both taps
            a, _, _ = bulk(path, 'a1')
            f, _, _ = bulk(path, 'front')
            fa = f.drop_duplicates(['seq', 'len'], keep='first').set_index(['seq', 'len'])
            aa = a.drop_duplicates(['seq', 'len'], keep='first').set_index(['seq', 'len'])
            common = fa.index.intersection(aa.index)
            tf = fa.loc[common].t_ticks.to_numpy(np.int64)
            ta = aa.loc[common].t_ticks.to_numpy(np.int64)
            order = np.argsort(tf)
            tf, ta = tf[order], ta[order]
            delay_us = (ta - tf) * 1e6 / res
            jitter = delay_us - np.min(delay_us)
            t_rel = (tf - tf[0]) / res
            sec = np.floor(t_rel / 0.5).astype(int)
            per_half = [float(np.percentile(jitter[sec == s], 90)) for s in np.unique(sec) if np.sum(sec == s) > 50]
            ipi_f, ipi_a = np.diff(tf) * 1e6 / res, np.diff(ta) * 1e6 / res
            path_rows.append({'arm': arm, 'flow': idx, 'matched': int(len(common)),
                              'matched_fraction_a1': len(common) / len(a), 'jitter_p50_us': float(np.median(jitter)),
                              'jitter_p90_us': float(np.percentile(jitter, 90)),
                              'jitter_p99_us': float(np.percentile(jitter, 99)),
                              'halfsec_p90_jitter_min_us': min(per_half), 'halfsec_p90_jitter_max_us': max(per_half),
                              'halfsec_p90_jitter_acf1': float(np.corrcoef(per_half[:-1], per_half[1:])[0, 1]),
                              'ipi_front_b2b': float(np.mean(ipi_f < 150)), 'ipi_a1_b2b': float(np.mean(ipi_a < 150)),
                              'ipi_front_p50_us': float(np.median(ipi_f)), 'ipi_a1_p50_us': float(np.median(ipi_a))})
            print(arm, idx, 'blocks', {t: len(flows[(arm, idx, t)]) for t in ['a1', 'front']}, flush=True)
        # cross-run: two no-event flows of the same arm, same block index
        for rep in [1, 2, 3]:
            for tap in ['a1', 'front']:
                x, y = flows[(arm, 2 * rep - 1, tap)], flows[(arm, 2 * rep, tap)]
                for i in range(min(len(x), len(y))):
                    p, d = p_of(x[i], y[i])
                    pair_rows.append({'arm': arm, 'rep': rep, 'tap': tap, 'i': i, 'D': d, 'p': p})

    for name, rows in [('lag_tests', lag_rows), ('cross_run_tests', pair_rows), ('path_jitter', path_rows)]:
        with (OUT / f'{name}.csv').open('w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    summary = {'lag_curve': {}, 'cross_run': {}, 'mechanism': {}, 'multiple_testing': {}}
    for tap in ['a1', 'front']:
        for lag in LAGS:
            r = [x for x in lag_rows if x['tap'] == tap and x['lag_blocks'] == lag]
            summary['lag_curve'][f'{tap}_lag{lag}'] = {
                'tests': len(r), 'lag_s_mean': float(np.mean([x['lag_s'] for x in r])),
                'reject_p_le_0_10': float(np.mean([x['p'] <= .1 for x in r])),
                'reject_scaled': float(np.mean([x['p_scaled'] <= .1 for x in r])),
                'D_median': float(np.median([x['D'] for x in r]))}
        c = [x for x in pair_rows if x['tap'] == tap]
        summary['cross_run'][tap] = {'tests': len(c), 'reject_p_le_0_10': float(np.mean([x['p'] <= .1 for x in c])),
                                     'D_median': float(np.median([x['D'] for x in c]))}
        r = [x for x in lag_rows if x['tap'] == tap]
        D = [x['D'] for x in r]
        summary['mechanism'][tap] = {k: float(spearmanr(D, [x[k] for x in r]).statistic)
                                     for k in ['dlog_mean', 'd_b2b', 'd_gap']}
    # Q4: under independence, P(all K pass) = (1 - r)^K for per-window rejection r
    for label, r in [('finite_iid_nominal', 0.095465),
                     ('a1_adjacent', summary['lag_curve']['a1_lag1']['reject_p_le_0_10']),
                     ('a1_cross_run', summary['cross_run']['a1']['reject_p_le_0_10'])]:
        summary['multiple_testing'][label] = {f'K{k}': (1 - r) ** k for k in [6, 12, 34, 171]}
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (OUT / 'input_manifest.json').write_text(json.dumps(hashes, indent=2) + '\n')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
