"""Ordinal MQTT interval decomposition, gated by full trace/sequence coverage."""
import csv
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np

from rcd.netexp.analyze_exp1_tls import read_flow, redirection
from scripts.audits.summarize_packet_pacing_20261027 import ks

BASE = Path('results/trial/exp1_tls')
OUT = BASE/'mqtt_interval_decomposition_20261027'
ARMS = ['mqtt_thread_trace', 'mqtt_single_loop', 'mqtt_deadline_control',
        'mqtt_poll_after', 'mqtt_poll_after_slack']


def components(deadlines, publish, writes, a1, front):
    deadlines, publish, writes, a1, front = [np.asarray(x, dtype=np.int64)
        for x in [deadlines, publish, writes, a1, front]]
    assert len({len(x) for x in [deadlines, publish, writes, a1, front]}) == 1
    result = {'deadline_interval': np.diff(deadlines),
        'scheduler_delta': np.diff(publish-deadlines),
        'publish_to_write_delta': np.diff(writes-publish),
        'write_to_a1_delta': np.diff(a1)-np.diff(writes),
        'a1_to_front_delta': np.diff(front)-np.diff(a1)}
    assert np.array_equal(sum(result.values()), np.diff(front)), 'Interval closure failed'
    result.update(publish_interval=np.diff(publish), write_interval=np.diff(writes),
                  a1_interval=np.diff(a1), front_interval=np.diff(front))
    return result


def validate_stream(sequences, lengths):
    assert len(sequences) == len(set(sequences)), 'Retransmission/duplicate payload sequence'
    assert all((int(b)-int(a)) % 2**32 == int(n)
        for a, b, n in zip(sequences, sequences[1:], lengths)), 'Missing/reordered TCP payload'


def trace(run):
    with (run/'publish_timing.csv').open() as fh: rows = list(csv.DictReader(fh))
    starts = sorted((r for r in rows if r['event']=='publish_start'), key=lambda r: int(r['index']))
    writes = sorted((r for r in rows if r['event']=='socket_write' and r['packet_type']=='3'),
                    key=lambda r: int(r['start_ns']))
    assert len(starts) == len(writes) == 8700, 'Missing trace entries'
    assert [int(r['index']) for r in starts] == list(range(8700))
    assert all(int(r['size']) == int(r['sent']) == 1026 for r in writes), 'Partial/coalesced writes'
    assert all(int(a['t_ns']) <= int(b['start_ns']) for a, b in zip(writes, writes[1:])), 'Overlapping sends; ordinal mapping unproven'
    connect = [r for r in rows if r['event']=='socket_write' and r['packet_type']=='1']
    assert len(connect)==1 and int(connect[0]['size'])==int(connect[0]['sent']), 'CONNECT trace missing/partial'
    allowed_lengths = {int(r['sent']) for r in rows if r['event']=='socket_write'}
    packets = {}
    for name in ['a1', 'front']:
        flow = read_flow(run/(name+'.pcap'), 1883)
        assert not ((flow['flags'] & 4) > 0).any(), 'TCP reset'
        data = flow[flow.c2s & (flow.len > 0)]
        validate_stream(data.seq.tolist(), data.len.tolist())
        assert int(data.len.iloc[0])==int(connect[0]['sent']), 'Capture start not anchored by CONNECT'
        assert set(data.len).issubset(allowed_lengths), 'Packetization differs from write boundaries'
        pubs = data[data.len == 1026]
        assert 2 <= len(pubs) <= 8700, 'Wrong PUBLISH count'
        ticks = pubs.t_ticks.to_numpy(np.int64)
        assert np.all(np.diff(ticks) >= 0), 'Capture timestamp inversion'
        packets[name] = {'seq': pubs.seq.to_numpy(), 'ticks': ticks,
            'ns': ticks*(10**9//flow.attrs['timestamp_resolution']),
            'epoch': pubs.t.to_numpy(), 'flow_start': float(flow.t.min()), 'connect_seq': int(data.seq.iloc[0])}
    count = min(len(packets['a1']['seq']), len(packets['front']['seq']))
    assert packets['a1']['connect_seq']==packets['front']['connect_seq'], 'Different CONNECT sequence'
    assert np.array_equal(packets['a1']['seq'][:count], packets['front']['seq'][:count]), 'Different public packet prefix'
    assert all(int(w['start_ns']) >= int(p['t_ns']) for p, w in zip(starts, writes)), 'Ordinal publish/send ordering unproven'
    coverage = {'matched_publishes': count, 'captured_publishes': {k: len(v['seq']) for k, v in packets.items()},
                'full_capture_eligible': all(len(v['seq'])==8700 for v in packets.values())}
    values = components([int(r['deadline_ns']) for r in starts[:count]], [int(r['t_ns']) for r in starts[:count]],
                        [int(r['start_ns']) for r in writes[:count]], packets['a1']['ns'][:count], packets['front']['ns'][:count])
    packets['a1']['epoch'] = packets['a1']['epoch'][:count]
    return values, packets['a1'], coverage


def describe(values):
    a = np.asarray(values, dtype=float)/1000
    return {'n': len(a), 'mean_us': float(a.mean()), 'sd_us': float(a.std(ddof=1)),
        'rms_us': float(np.sqrt(np.mean(a*a))),
        'p01_p50_p99_us': list(map(float, np.quantile(a, [.01, .5, .99])))}


def main():
    OUT.mkdir(parents=True, exist_ok=True); rows = []; hashes = {}
    for arm in ARMS:
        root = BASE/(arm+'_20261027')
        for rep in [1, 2, 3]:
            paths = [root/f'redirect/mqtt_r{rep}', root/f'control/mqtt_r{2*rep-1}', root/f'control/mqtt_r{2*rep}']
            offset = redirection(paths[0], 'mqtt'); assert offset is not None
            group = {}; entry = {'arm': arm, 'rep': rep, 'runs': {}, 'diagnostic_ks': {}}
            for phase, run in zip(['redirect', 'control', 'repeat'], paths):
                try:
                    values, packets, coverage = trace(run)
                    lo = packets['flow_start']+offset
                    assert packets['epoch'][0] <= lo and packets['epoch'][-1] >= lo+20, 'Incomplete 20s capture window'
                    select = ((packets['epoch'][:-1] >= lo) & (packets['epoch'][1:] <= lo+20))
                    selected = {k: v[select] for k, v in values.items()}
                    assert select.sum() >= 500, 'Insufficient matched intervals'
                    group[phase] = selected
                    error = (selected['front_interval']-selected['deadline_interval'])/1000
                    covariance = {k: float(np.cov(v/1000, error, ddof=1)[0, 1])
                        for k, v in selected.items() if k.endswith('_delta')}
                    assert np.isclose(sum(covariance.values()), np.var(error, ddof=1))
                    entry['runs'][phase] = {'eligible': True, 'run': str(run), **coverage,
                        'captured_prefix_s': float(packets['epoch'][-1]-packets['epoch'][0]),
                        'captured_prefix': {k: describe(v) for k, v in values.items()},
                        'primary_time_bounds_publish_only': {k: describe(v) for k, v in selected.items()},
                        'variance_covariance_contributions_us2': covariance,
                        'total_front_error_variance_us2': float(np.var(error, ddof=1))}
                except AssertionError as exc:
                    entry['runs'][phase] = {'eligible': False, 'run': str(run), 'reason': str(exc)}
                for p in [run/'publish_timing.csv', run/'a1.pcap', run/'front.pcap']:
                    with p.open('rb') as fh: hashes[str(p)] = hashlib.file_digest(fh, 'sha256').hexdigest()
            for a, b, label in [('redirect', 'control', 'primary_pair'), ('repeat', 'control', 'repeat_pair')]:
                if a in group and b in group:
                    entry['diagnostic_ks'][label] = {k: ks(group[a][k], group[b][k])
                        for k in ['publish_interval', 'write_interval', 'a1_interval', 'front_interval']}
            rows.append(entry); print(arm, rep, {k: v['eligible'] for k, v in entry['runs'].items()}, flush=True)
    (OUT/'comparison.json').write_text(json.dumps({'rows': rows,
        'note': 'Diagnostic PUBLISH-only intervals; primary raw-bulk KS unchanged. No absolute perf-counter/epoch anchor assumed. '
                'Cross-clock interval differences include potential rate drift and microsecond timestamp quantization. '
                'Covariance contributions may be negative; largest component SD is not proof of a causal variance share. '
                'Eligibility failures retained, not removed or repaired; no automatic promotion.'}, indent=2)+'\n')
    (OUT/'input_manifest.json').write_text(json.dumps(hashes, indent=2)+'\n')
    source = OUT/'source'; source.mkdir(exist_ok=True)
    shutil.copyfile(__file__, source/Path(__file__).name)


if __name__ == '__main__': main()
