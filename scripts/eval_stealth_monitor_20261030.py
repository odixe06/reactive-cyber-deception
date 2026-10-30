"""P6b stealth monitor (2026-10-30, outside the paper), offline on the fresh H2 cohort.

Statistic per flow and tap: r = share of 500-IPI windows in [event, event+20 s] whose KS p<=.10
against the 500 IPI right before the alert (same flow). Event = handover_done for the redirect flow;
the two no-event control flows of the same rep use the same offsets (placebo).
Threshold: leave-one-out max of r over the other placebo flows of the same tap (12 controls).
Positive controls: add i.i.d. U(0, J) us delay to every post-event timestamp of a control flow
(J = 5/10/20/50 us; a decoy path with extra jitter) and a constant +2 ms shift (KS must stay blind).
Reports false alarms on placebo flows, alarms on real redirects and detection rate per J.
"""
import csv
import json
import warnings
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp

from rcd.netexp.analyze_exp1_tls import read_flow, redirection
from scripts.run_h2_calibration_20261027 import ARMS, OUT as SRC

OUT = Path('results/trial/exp1_tls/stealth_monitor_20261030')
N, H, JITTERS = 500, 20.0, [5, 10, 20, 50]


def ratio(ticks, res, alert, event, jitter_us=0.0, shift_us=0.0, seed=0):
    t = ticks.astype(np.float64)
    pre = np.diff(t[t < alert][-N - 1:])
    post_t = t[(t >= event) & (t <= event + H * res)]
    if jitter_us or shift_us:
        rng = np.random.default_rng(seed)
        post_t = np.sort(post_t + shift_us * res / 1e6 + rng.uniform(0, jitter_us * res / 1e6, len(post_t)))
    post = np.diff(post_t)
    wins = [post[i:i + N] for i in range(0, len(post) - N + 1, N)]
    if len(pre) < N or not wins:
        return None
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return float(np.mean([ks_2samp(pre, w).pvalue <= .1 for w in wins]))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    flows = []
    for arm in ARMS:
        for rep in [1, 2, 3]:
            paths = {'redirect': SRC / arm / f'redirect/h2_r{rep}', 'control': SRC / arm / f'control/h2_r{2 * rep - 1}',
                     'repeat': SRC / arm / f'control/h2_r{2 * rep}'}
            red_origin = float(read_flow(paths['redirect'] / 'a1.pcap', 8443).t.min())
            done = redirection(paths['redirect'], 'h2')
            ev = list(csv.DictReader((paths['redirect'] / 'controller/events.csv').open()))
            alert = next(float(r['t']) for r in ev if r['event'] == 'alert') - red_origin
            for phase, path in paths.items():
                origin = float(read_flow(path / 'a1.pcap', 8443).t.min())
                for tap in ['a1', 'front']:
                    f = read_flow(path / f'{tap}.pcap', 8443)
                    b = f[~f.c2s]
                    res = f.attrs['timestamp_resolution']
                    ticks = b.t_ticks.to_numpy(np.int64)
                    a_t, e_t = round((origin + alert) * res), round((origin + done) * res)
                    row = {'arm': arm, 'rep': rep, 'phase': phase, 'tap': tap, 'r': ratio(ticks, res, a_t, e_t)}
                    if phase != 'redirect':
                        for j in JITTERS:
                            row[f'r_jitter{j}'] = ratio(ticks, res, a_t, e_t, jitter_us=j, seed=rep * 100 + j)
                        row['r_shift2ms'] = ratio(ticks, res, a_t, e_t, shift_us=2000)
                    flows.append(row)
            print(arm, rep, flush=True)
    summary = {}
    for tap in ['a1', 'front']:
        placebo = [f for f in flows if f['tap'] == tap and f['phase'] != 'redirect']
        thr = lambda i: max(p['r'] for k, p in enumerate(placebo) if k != i)  # noqa: E731
        s = {'placebo_flows': len(placebo),
             'false_alarm': sum(p['r'] > thr(i) for i, p in enumerate(placebo)),
             'redirect_alarm': f"{sum(f['r'] > max(p['r'] for p in placebo) for f in flows if f['tap'] == tap and f['phase'] == 'redirect')}/6",
             'r_placebo_range': [min(p['r'] for p in placebo), max(p['r'] for p in placebo)],
             'r_redirect': [f['r'] for f in flows if f['tap'] == tap and f['phase'] == 'redirect']}
        for key in [f'r_jitter{j}' for j in JITTERS] + ['r_shift2ms']:
            s[f'detect_{key[2:]}'] = f"{sum(p[key] > thr(i) for i, p in enumerate(placebo))}/{len(placebo)}"
        summary[tap] = s
    (OUT / 'monitor.json').write_text(json.dumps({'summary': summary, 'flows': flows}, indent=1) + '\n')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
