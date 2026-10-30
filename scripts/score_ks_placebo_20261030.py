"""Score the parallel KS criteria fixed on 2026-10-30 on the fresh H2 cohort (offline, existing ks_tests.csv).

KS-placebo: share of failing windows (p<=.10) redirect-vs-control minus repeat-control-vs-control,
same rep/tap/index; pass when <= +5 points. Effect-D: median D(redirect) - median D(repeat).
KS-local: 500 IPI just before/after completion in the redirect flow, p>.10, next to the same test on
both no-event flows at the same offset (placebo). Primary (every window p>.10) reported unchanged.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

SRC = Path('results/trial/exp1_tls/h2_loadcalibration_20261027/ks_tests.csv')
OUT = Path('results/trial/exp1_tls/ks_root_cause_20261030/placebo_criteria.json')
MARGIN = 0.05


def main():
    g = defaultdict(list)
    for r in csv.DictReader(SRC.open()):
        if r['n'] == '500':
            g[(r['arm'], r['rep'], r['tap'], r['phase_or_pair'], r['method'])].append(r)
    rows = []
    for arm in ['control52', 'calibrated5364']:
        for rep in ['1', '2', '3']:
            for tap in ['a1', 'front']:
                red = g[(arm, rep, tap, 'redirect_control', 'indexed')]
                rpt = g[(arm, rep, tap, 'repeat_control', 'indexed')]
                fr = np.mean([float(x['p_exact_requested']) <= .1 for x in red])
                fp = np.mean([float(x['p_exact_requested']) <= .1 for x in rpt])
                local = {ph: [float(x['p_exact_requested']) for x in g[(arm, rep, tap, ph, 'nearest_completion')]]
                         for ph in ['redirect', 'control', 'repeat']}
                rows.append({'arm': arm, 'rep': int(rep), 'tap': tap, 'windows': len(red),
                             'primary_all_p_gt_0_10': all(float(x['p_exact_requested']) > .1 for x in red),
                             'fail_redirect': round(float(fr), 4), 'fail_repeat_placebo': round(float(fp), 4),
                             'ks_placebo_delta': round(float(fr - fp), 4), 'ks_placebo_pass': bool(fr - fp <= MARGIN),
                             'effect_D': round(float(np.median([float(x['D']) for x in red]) -
                                                     np.median([float(x['D']) for x in rpt])), 4),
                             'ks_local_p': local, 'ks_local_pass': bool(local['redirect'] and local['redirect'][0] > .1)})
    summary = {tap: {k: f"{sum(r[k] for r in rows if r['tap'] == tap)}/6" for k in
                     ['primary_all_p_gt_0_10', 'ks_placebo_pass', 'ks_local_pass']} for tap in ['a1', 'front']}
    OUT.write_text(json.dumps({'margin': MARGIN, 'summary': summary, 'rows': rows}, indent=1) + '\n')
    print(json.dumps(summary))
    for r in rows:
        print(r['arm'], r['rep'], r['tap'], r['fail_redirect'], r['fail_repeat_placebo'], r['ks_placebo_delta'],
              r['effect_D'], r['ks_local_p']['redirect'], r['ks_local_p']['control'])


if __name__ == '__main__':
    main()
