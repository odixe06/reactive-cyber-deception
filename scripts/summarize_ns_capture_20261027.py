"""Same selected packets: native-ns versus floor-to-us KS sensitivity, never a metric replacement."""
import csv
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp

from rcd.netexp.analyze_exp1_tls import analyse, read_flow, redirection

ROOT = Path('results/trial/exp1_tls/timestamp_ns_20261027')


def intervals(ticks):
    ticks = np.asarray(ticks, dtype=np.int64)
    return {'ns': np.diff(ticks), 'us_floor': np.diff(ticks//1000)}


def main():
    rows = []; tests = []
    for rep in range(1, 4):
        paths = {'redirect': ROOT/f'redirect/h2_r{rep}',
                 'control': ROOT/f'control/h2_r{2*rep-1}', 'repeat': ROOT/f'control/h2_r{2*rep}'}
        assert all((p/'meta.json').exists() for p in paths.values()), rep
        r = redirection(paths['redirect'], 'h2'); assert r is not None
        row = {'rep': rep, 'primary_native_ns': analyse(paths['redirect'], paths['control']), 'captures': {}}
        # Each run uses the same offset from its first public packet, as primary.
        for point, filename in [('arrival', 'a1.pcap'), ('source', 'front.pcap')]:
            samples = {}
            for phase, path in paths.items():
                flow = read_flow(path/filename, 8443)
                assert flow.attrs['timestamp_resolution']==10**9, (path, filename)
                lo = read_flow(path/'a1.pcap', 8443).t.min()+r if point=='source' else flow.t.min()+r
                selected = flow[(~flow.c2s) & (flow.t>=lo) & (flow.t<=lo+20)]
                samples[phase] = intervals(selected.t_ticks.to_numpy(np.int64))
                row['captures'][point+'_'+phase] = {'packets': len(selected),
                    'sub_us_timestamp_fraction': float(np.mean(selected.t_ticks.to_numpy(np.int64)%1000!=0)),
                    'negative_native_intervals': int(np.sum(samples[phase]['ns']<0))}
            for pair, a, b in [('redirect_control', 'redirect', 'control'), ('repeat_control', 'repeat', 'control')]:
                n = min(len(samples[a]['ns']), len(samples[b]['ns']))
                for start in range(0, n-499, 500):
                    out = {'rep': rep, 'point': point, 'pair': pair, 'window': start//500}
                    for mode in ['ns', 'us_floor']:
                        x, y = [samples[p][mode][start:start+500] for p in [a, b]]
                        result = ks_2samp(x, y, alternative='two-sided', method='auto')
                        out['D_'+mode] = float(result.statistic); out['p_'+mode] = float(result.pvalue)
                        out['valid_'+mode] = bool(np.all(x>=0) and np.all(y>=0))
                    out['verdict_flips'] = bool((out['p_ns']>.1)!=(out['p_us_floor']>.1))
                    tests.append(out)
        rows.append(row); print('ns audit replicate', rep, flush=True)
    with (ROOT/'window_tests.csv').open('w', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=list(tests[0])); writer.writeheader(); writer.writerows(tests)
    output = {'rows': rows, 'verdict_flips': sum(t['verdict_flips'] for t in tests), 'windows': len(tests),
        'invalid_windows': sum(not t['valid_ns'] for t in tests),
        'note': 'Both resolutions use exactly the same selected packet records and 500-IPI blocks. Negative intervals mark sampling invalid; none filtered. Native primary uses existing analyzer; this is a separate diagnostic cohort, no automatic promotion or resolution chosen by p.'}
    (ROOT/'comparison.json').write_text(json.dumps(output, indent=2)+'\n')
    hashes = {}
    for p in ROOT.rglob('*'):
        if p.is_file() and 'source' not in p.parts and p.name not in ['README.md', 'comparison.json', 'window_tests.csv', 'raw_manifest.json']:
            with p.open('rb') as fh: hashes[str(p.relative_to(ROOT))] = hashlib.file_digest(fh, 'sha256').hexdigest()
    (ROOT/'raw_manifest.json').write_text(json.dumps(hashes, indent=2)+'\n')
    shutil.copyfile(__file__, ROOT/'source'/Path(__file__).name)


if __name__ == '__main__': main()
