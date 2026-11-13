"""SSH file-read suite metrics: server-to-client bulk, distinct from frozen upload baseline."""
import csv
import json
from pathlib import Path
import socket

import dpkt
import numpy as np

from experiments.exp1_spe.ks import first_ipi, handover_done, ks_pair
from experiments.exp1_spe.wire import modal_segments, retransmits
from rcd.netexp.analyze_exp1_tls import read_flow, rtt_samples


def connections(pcap):
    identities, syns, resets = set(), set(), 0
    with Path(pcap).open('rb') as fh:
        for _, packet in dpkt.pcap.Reader(fh):
            ip = dpkt.ethernet.Ethernet(packet).data
            if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.tcp.TCP):
                continue
            tcp = ip.data
            if 4433 not in (tcp.sport, tcp.dport):
                continue
            c2s = tcp.dport == 4433
            identity = (socket.inet_ntoa(ip.src if c2s else ip.dst), tcp.sport if c2s else tcp.dport,
                        socket.inet_ntoa(ip.dst if c2s else ip.src), 4433)
            identities.add(identity)
            if c2s and tcp.flags & dpkt.tcp.TH_SYN and not tcp.flags & dpkt.tcp.TH_ACK:
                syns.add((identity, tcp.seq))
            resets += bool(tcp.flags & dpkt.tcp.TH_RST)
    return {'connections': sorted(identities), 'unique_connection_count': len(identities),
            'distinct_client_syns': len(syns), 'rst': resets}


def window_stats(df, start, seconds=20):
    rtt = rtt_samples(df)
    # SSH suite downloads file bodies, whereas the paper-style baseline uploads.
    bulk = df[(~df.c2s) & (df.len > 0) & (df.t >= start) & (df.t <= start + seconds)]
    return {'rtt_ms': float(rtt[(rtt.t >= start) & (rtt.t <= start + seconds)].rtt_ms.median()),
            'th_mbps': float(bulk.len.sum() * 8 / seconds / 1e6),
            'legacy_retrans_pct': float(100 * bulk.seq.duplicated().sum() / len(bulk)) if len(bulk) else None}


def completion_gap(run, cut):
    if not (run / 'content.csv').is_file():
        return None
    with (run / 'content.csv').open() as fh:
        times = [float(row['t_done']) for row in csv.DictReader(fh) if row['status'] == 'ok']
    before, after = [t for t in times if t < cut], [t for t in times if t >= cut]
    return (min(after) - max(before)) * 1000 if before and after else None


def run_pair(red, control):
    identities = {arm: connections(run / 'a1.pcap') for arm, run in (('redirect', red), ('control', control))}
    done = handover_done(red)
    if done is None or not all(x['unique_connection_count'] for x in identities.values()):
        return {'verdict': 'N/A', 'reason': 'missing handover or public connection', 'identities': identities,
                'functional_checks': {'handover_and_connection': False}}
    r, c = (read_flow(run / 'a1.pcap', 4433) for run in (red, control))
    offset, res = done - r.t.min(), r.attrs['timestamp_resolution']
    c_done = c.t.min() + offset
    a, b = window_stats(r, done), window_stats(c, c_done)
    delta_rtt = a['rtt_ms'] - b['rtt_ms']
    delta_th = 100 * (a['th_mbps'] / b['th_mbps'] - 1) if b['th_mbps'] else None
    split = round(done * res)
    c_split = int(c.t_ticks.min()) + split - int(r.t_ticks.min())
    score = ks_pair(first_ipi(r[(~r.c2s) & (r.len > 0)].t_ticks.to_numpy(), split),
                    first_ipi(c[(~c.c2s) & (c.len > 0)].t_ticks.to_numpy(), c_split))
    overlap = retransmits(r, False, done - .3)
    with (red / 'controller/events.csv').open() as fh:
        events = list(csv.DictReader(fh))
    alerts = [json.loads(event['detail']) for event in events if event['event'] == 'alert']
    sent = r[r.c2s & (r.len > 0) & ((r['flags'] & 0x18) == 0x18)]
    hits = np.flatnonzero(sent.seq.to_numpy() == alerts[0]['alert_seq']) if alerts and 'alert_seq' in alerts[0] else []
    ordinal = int(hits[0]) + 1 if len(hits) else None
    migration = red / 'migrate.json'
    transfer = json.loads(migration.read_text().splitlines()[0]) if migration.exists() else {'ok': False}
    meta = json.loads((red / 'meta.json').read_text())
    functional = {'migration_ok': transfer['ok'], 'no_rst': not any(x['rst'] for x in identities.values()),
                  'one_public_connection_each': all(x['unique_connection_count'] == x['distinct_client_syns'] == 1 for x in identities.values()),
                  'alert_packet_100': ordinal == 100,
                  'full_20s_bulk_window_each': bool(r[(~r.c2s) & (r.len > 0)].t.max() >= done + 20 and
                                                   c[(~c.c2s) & (c.len > 0)].t.max() >= c_done + 20),
                  'session_continues': bool(r.t.max() >= meta['t_start'] + 55 and identities['redirect']['rst'] == 0)}
    budgets = {'signed_delta_rtt_le_3ms': delta_rtt <= 3, 'abs_delta_rtt_le_3ms': abs(delta_rtt) <= 3,
               'abs_delta_th_le_2pct': delta_th is not None and abs(delta_th) <= 2,
               'legacy_retrans_lt_0_2pct': a['legacy_retrans_pct'] is not None and a['legacy_retrans_pct'] < .2,
               'overlap_lt_0_2pct': overlap['pct'] < .2}
    return {'bulk_direction': 'server_to_client', 'window_s': 20, 'offset_s': float(offset),
            'redirect': a, 'control': b, 'd_rtt_ms': delta_rtt, 'd_th_pct': delta_th,
            'segments_redirect': modal_segments(r, split), 'segments_control': modal_segments(c, c_split),
            'overlap': overlap, 'ks_descriptive': score, 'empirical_p': None, 'identities': identities,
            'alert_pkt': ordinal, 'functional_checks': {k: bool(v) for k, v in functional.items()},
            'budget_checks': {k: bool(v) for k, v in budgets.items()},
            'agent_wall_s': transfer.get('wall_s'),
            'completion_gap_redirect_ms': completion_gap(red, done),
            'completion_gap_control_ms': completion_gap(control, c_done)}
