"""All fresh full Exp2 pairs, source provenance, packet criteria and resource costs."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path('results/trial/exp2/quiet_console_resumed_20261027')


def main():
    frames = {}
    for mode in ['control', 'quiet']:
        path = ROOT/'full'/mode
        assert len(list(path.glob('blocking_ack_r*/meta.json'))) == 3, mode
        subprocess.run([sys.executable, '-m', 'rcd.netexp.analyze_exp2', '--root', str(path)], check=True)
        frames[mode] = pd.read_csv(path/'rounds.csv').set_index('rep')
    criteria = ['alert_at_100', 'redirected_at_paper_pkt', 'no_loss', 'no_rst',
                'same_ip_mac', 'no_extra_hop', 'size_unchanged', 'no_server_retrans']
    measures = ['kpi2_ready_s', 'boot_s', 'rtt_max', 'rtt_max_during_cloning',
                'kpi1_rss_mb_peak', 'kpi1_overlay_mb', 'server_retrans']
    conditions = json.loads((ROOT/'session/conditions.json').read_text())
    output = {'conditions': conditions, 'arms': {}, 'paired_quiet_minus_control': [],
        'note': 'Fresh paired N=3 per arm; preceding interrupted runs excluded without deleting them. '
                'Direct kernel + quiet flags are a combined mechanism outside the paper; '
                'ACK splitting inherited equally. Cold guest boot, potentially warm host cache. '
                'Readiness is both TCP services, payload remains blocking. No automatic promotion.'}
    for mode, frame in frames.items():
        output['arms'][mode] = {'runs': frame.reset_index().to_dict('records'),
            'function_passes': int(((frame.n == 125) & frame[criteria].all(axis=1)).sum()),
            'measures': {k: {'mean': float(frame[k].mean()), 'sd': float(frame[k].std(ddof=1))}
                         for k in measures}}
    for rep in [1, 2, 3]:
        output['paired_quiet_minus_control'].append({'rep': rep,
            **{k: float(frames['quiet'].loc[rep, k]-frames['control'].loc[rep, k]) for k in measures}})
    (ROOT/'comparison.json').write_text(json.dumps(output, indent=2)+'\n')
    hashes = {}
    for path in ROOT.rglob('*'):
        if path.is_file() and path.name not in ['README.md', 'raw_manifest.json', 'comparison.json']:
            with path.open('rb') as fh: hashes[str(path.relative_to(ROOT))] = hashlib.file_digest(fh, 'sha256').hexdigest()
    (ROOT/'raw_manifest.json').write_text(json.dumps(hashes, indent=2)+'\n')
    (ROOT/'source'/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
    print(json.dumps({m: v['function_passes'] for m, v in output['arms'].items()}), flush=True)
    print(json.dumps(output['paired_quiet_minus_control'], indent=2), flush=True)


if __name__ == '__main__': main()
