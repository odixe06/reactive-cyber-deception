"""All loadcurve rounds, including failures; real DAQ counters and per-role costs."""
import hashlib
import json
import math
import socket
from collections import Counter, defaultdict
from pathlib import Path

import dpkt
import numpy as np
import pandas as pd

from rcd.netexp.analyze_exp1 import load_run, summarize
from rcd.netexp.snort_stats import daq_stats

BASE = Path('results/trial/exp4')


def finite(value):
    if isinstance(value, dict): return {k: finite(v) for k, v in value.items()}
    if isinstance(value, list): return [finite(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value): return None
    return value


def main():
    all_rows = []
    for method in ['normal', 'hping', 'deadline']:
        root = BASE/f'loadcurve_{method}_20261027'; rows = []
        for run in sorted(root.glob('pps*/*/one_*_r*')):
            if not (run/'meta.json').exists(): continue
            meta = json.loads((run/'meta.json').read_text()); rep = int(run.name.rsplit('r', 1)[1])
            rate = int(run.parent.parent.name[3:]); phase = run.parent.name
            row = {'method': method, 'rate': rate, 'phase': phase, 'run': str(run),
                **summarize({('one', 'sat' if rate else 'nosat', rep): load_run(run)}).iloc[0].to_dict()}
            row['phase_function_ok'] = bool(row['no_loss'] and row['no_rst'] and row['server_retrans']==0
                and row['same_ip_mac'] and row['no_extra_hop'] and row['size_unchanged']
                and row['alert_at_paper_pkts'] and (row['redirected_as_paper'] and row['cut_pkt']==101
                    if phase=='redirect' else row['handovers']==0 and row['honey_msgs']==0))
            row['daq'] = daq_stats((run/'ids_stats.log').read_text())
            scopes = pd.read_csv(run/'scope_samples.csv'); row['scopes'] = {}
            for role, data in scopes.groupby('role'):
                data = data.sort_values('t'); first, last = data.iloc[0], data.iloc[-1]
                duration = last.t-first.t; periods = last.nr_periods-first.nr_periods
                row['scopes'][role] = {'cpu_one_core_pct': (last.usage_usec-first.usage_usec)/duration/10000,
                    'peak_memory_mib': data.memory_current.max()/2**20,
                    'throttled_period_pct': 100*(last.nr_throttled-first.nr_throttled)/periods if periods else None}
            processes = pd.read_csv(run/'process_samples.csv'); row['process_costs'] = {}
            for role, data in processes.groupby('role'):
                duration = data.t.max()-data.t.min(); costs = defaultdict(float)
                for (_, _, name), group in data.groupby(['pid', 'start_ticks', 'name']):
                    group = group.sort_values('t'); first, last = group.iloc[0], group.iloc[-1]
                    costs[name] += 100*(last.user_s+last.system_s-first.user_s-first.system_s)/duration
                row['process_costs'][role] = dict(costs)
            sources = defaultdict(list); lengths = Counter(); replies = 0
            for pcap in sorted((run/'pcap').glob('*.pcap')):
                with pcap.open('rb') as fh:
                    for stamp, raw in dpkt.pcap.Reader(fh):
                        ip = dpkt.ethernet.Ethernet(raw).data
                        if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.icmp.ICMP): continue
                        if ip.data.type==8:
                            sources[socket.inet_ntoa(ip.src)].append(round(stamp*10**6)); lengths[ip.len] += 1
                        elif ip.data.type==0: replies += 1
            client = pd.read_csv(run/'rtt_a1.csv'); lo = float(client.t_send.iloc[0])+1; hi = lo+10
            row['mirror_icmp'] = {'request_count': sum(map(len, sources.values())), 'reply_count': replies,
                'ip_lengths': dict(lengths), 'pre_attack_window_s': [lo, hi],
                'echo_per_s_pre_attack': sum(sum(lo*1e6<=t<hi*1e6 for t in stamps) for stamps in sources.values())/10,
                'source_interval_quantiles_us': {src: list(map(float, np.quantile(np.diff(sorted(stamps)), [.1, .5, .9, .99])))
                    for src, stamps in sources.items() if len(stamps)>1},
                'note': 'Collector visibility; not a substitute for Snort DAQ counters. Integer microsecond differences.'}
            row['sender_stats'] = [json.loads(p.read_text()) for p in sorted(run.glob('sat*_paced.json'))]
            rows.append(finite(row))
        out = {'rows': rows, 'complete_runs': len(rows), 'phase_function_passes': sum(r['phase_function_ok'] for r in rows),
            'note': 'No automatic promotion. Normal reference shared, not duplicated per method. CPU per host core; controller budget is not calibrated Pi. PID deltas undercount short-lived processes. All failures retained.'}
        (root/'comparison.json').write_text(json.dumps(out, indent=2, allow_nan=False)+'\n')
        hashes = {}
        for p in root.rglob('*'):
            if p.is_file() and p.name not in ['README.md', 'raw_manifest.json', 'comparison.json']:
                hashes[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
        (root/'raw_manifest.json').write_text(json.dumps(hashes, indent=2)+'\n')
        all_rows.extend(rows); print(method, len(rows), 'functional', out['phase_function_passes'], flush=True)
    (BASE/'loadcurve_session_20261027/all_rounds.json').write_text(json.dumps(finite(all_rows), indent=2, allow_nan=False)+'\n')


if __name__ == '__main__': main()
