"""Follow-up to audit_ks_root_cause_20261030: is KS D between Attacker blocks explained by the
microsecond jitter level of the paced IPI, rather than by rate? Diagnostic only."""
import json

import numpy as np
from scipy.stats import ks_2samp, spearmanr

from scripts.audit_ks_root_cause_20261030 import N, OUT, bulk
from scripts.run_h2_calibration_20261027 import ARMS, OUT as SRC


def main():
    rows = []
    for arm in ARMS:
        for idx in range(1, 7):
            for tap in ['a1', 'front']:
                df, res, _ = bulk(SRC / arm / f'control/h2_r{idx}', tap)
                us = np.diff(df.t_ticks.to_numpy(np.int64)) * 1e6 / res
                mode = float(np.median(us))
                blocks = [us[i:i + N] for i in range(0, len(us) - N + 1, N)]
                feat = [{'mad': float(np.mean(np.abs(b - mode))), 'at_mode': float(np.mean(np.abs(b - mode) <= 1)),
                         'mean': float(b.mean())} for b in blocks]
                for lag in [1, 8, 55]:
                    for i in range(len(blocks) - lag):
                        r = ks_2samp(blocks[i], blocks[i + lag])
                        f, g = feat[i], feat[i + lag]
                        rows.append({'arm': arm, 'tap': tap, 'lag': lag, 'D': float(r.statistic),
                                     'reject': bool(r.pvalue <= .1), 'd_mad': abs(f['mad'] - g['mad']),
                                     'd_at_mode': abs(f['at_mode'] - g['at_mode']),
                                     'd_mean': abs(f['mean'] - g['mean']), 'mad': (f['mad'] + g['mad']) / 2,
                                     'at_mode': (f['at_mode'] + g['at_mode']) / 2})
            print(arm, idx, flush=True)
    out = {}
    for tap in ['a1', 'front']:
        r = [x for x in rows if x['tap'] == tap]
        D = [x['D'] for x in r]
        out[tap] = {'pairs': len(r), 'spearman_D': {k: float(spearmanr(D, [x[k] for x in r]).statistic)
                                                    for k in ['d_mad', 'd_at_mode', 'd_mean']},
                    'mean_abs_dev_from_mode_us': float(np.mean([x['mad'] for x in r])),
                    'share_within_1us_of_mode': float(np.mean([x['at_mode'] for x in r]))}
        q = np.quantile([x['d_mad'] for x in r], [0, .25, .5, .75, 1])
        out[tap]['reject_by_d_mad_quartile'] = [
            float(np.mean([x['reject'] for x in r if lo <= x['d_mad'] <= hi])) for lo, hi in zip(q[:-1], q[1:])]
    (OUT / 'jitter_mechanism.json').write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
