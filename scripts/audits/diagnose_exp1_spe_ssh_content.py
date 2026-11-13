"""Offline window/echo diagnostics; never changes primary SSH suite metrics."""
import argparse
import json
from pathlib import Path

import pandas as pd

from experiments.exp1_spe.ks import handover_done
from rcd.netexp.analyze_exp1_tls import read_flow


def summary(values):
    return {'n': len(values), **{name: float(values.quantile(q)) if len(values) else None
                              for name, q in [('min', 0), ('median', .5), ('p99', .99)]}}


def diagnose(root):
    runs = {arm: root / 'f_d' / arm / 'ssh_r1' for arm in ('redirect', 'control')}
    frames = {arm: read_flow(run / 'a1.pcap', 4433) for arm, run in runs.items()}
    offset = handover_done(runs['redirect']) - frames['redirect'].t.min()
    output = {'scope': 'diagnostic only; frozen 20s primary unchanged', 'offset_s': offset, 'arms': {}}
    for arm, df in frames.items():
        cut = df.t.min() + offset
        sent = df[df.c2s & df.tsval.notna()].drop_duplicates('tsval').set_index('tsval').t
        echo = df[(~df.c2s) & df.tsecr.notna()].drop_duplicates('tsecr').copy()
        echo = echo[echo.tsecr.isin(sent.index)]
        echo['rtt_ms'] = (echo.t.to_numpy() - sent.loc[echo.tsecr].to_numpy()) * 1000
        app = pd.read_csv(runs[arm] / 'content.csv')
        app['latency_ms'] = (app.t_done - app.t_request) * 1000
        data = df[(~df.c2s) & (df.len > 0)]
        result = {'windows': {}, 'per_second': []}
        for low, high in [(-5, 0), (0, 1), (1, 5), (5, 20), (0, 20), (20, 40)]:
            e = echo[(echo.t >= cut + low) & (echo.t < cut + high)]
            b = data[(data.t >= cut + low) & (data.t < cut + high)]
            a = app[(app.t_done >= cut + low) & (app.t_done < cut + high)]
            result['windows'][f'{low}:{high}'] = {
                'echo_all_ms': summary(e.rtt_ms),
                'echo_pure_ack_ms': summary(e[e.len == 0].rtt_ms),
                'echo_with_data_ms': summary(e[e.len > 0].rtt_ms),
                'wire_mbps': float(b.len.sum() * 8 / (high-low) / 1e6),
                'app_completed': len(a), 'app_latency_ms': summary(a.latency_ms),
                'app_completed_body_mbps': float(a['size'].sum() * 8 / (high-low) / 1e6),
            }
        for low in range(-5, 40):
            e = echo[(echo.t >= cut + low) & (echo.t < cut + low + 1)]
            b = data[(data.t >= cut + low) & (data.t < cut + low + 1)]
            result['per_second'].append({'from_cut_s': low, 'wire_mbps': float(b.len.sum()*8/1e6),
                                         'rtt_ms': summary(e.rtt_ms)})
        output['arms'][arm] = result
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    report = diagnose(args.root)
    with (args.root / 'performance_diagnostic.json').open('x') as fh:
        json.dump(report, fh, indent=2, allow_nan=False)
        fh.write('\n')
    for arm, result in report['arms'].items():
        print(arm)
        for window, row in result['windows'].items():
            print(window, json.dumps(row))
