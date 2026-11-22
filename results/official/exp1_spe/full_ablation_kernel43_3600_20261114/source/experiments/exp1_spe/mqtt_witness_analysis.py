"""Reconcile MQTT attempts/queue returns/receiver ledger and explicit public flow."""
import csv
from collections import Counter
import hashlib
import json
from pathlib import Path
import socket

import dpkt
import numpy as np

from experiments.exp1_spe.ks import first_ipi, handover_done, ks_pair
from experiments.exp1_spe.mqtt_witness_client import payload, SIZE, TOPIC
from experiments.exp1_spe.wire import run_pair as wire_pair
from rcd.netexp.analyze_exp1_tls import analyse, read_flow


def read_csv(path):
    with path.open() as fh:
        return list(csv.DictReader(fh))


def application(run):
    run = Path(run)
    required = ['mqtt_client.json', 'mqtt.attempts.csv', 'mqtt.enqueued.csv', 'mqtt.received.csv']
    if not all((run / name).exists() for name in required):
        return {'checks': {'output_present': False}, 'reason': 'missing app output retained'}
    meta = json.loads((run / 'mqtt_client.json').read_text())
    attempts, queued, received = (read_csv(run / name) for name in required[1:])
    nonce = meta['nonce']
    sent = {int(row['index']): row for row in attempts}
    ac, qc = (Counter(int(row['index']) for row in rows) for rows in (attempts, queued))
    rc = Counter((row['nonce'], int(row['index'])) for row in received)
    expected = {(nonce, index): n for index, n in ac.items()}
    missing = sum(max(n - rc[key], 0) for key, n in expected.items())
    unexpected = sum(max(n - expected.get(key, 0), 0) for key, n in rc.items())
    corrupt, bad_time, latencies, ordered = 0, 0, [], []
    cut = handover_done(run)
    phases = {phase: {'attempts': 0, 'received': 0, 'missing': 0} for phase in ('before', 'inflight', 'after', 'uncut')}
    for row in received:
        index = int(row['index'])
        if row['nonce'] != nonce or index not in sent:
            continue
        attempt = sent[index]
        corrupt += int(row['sha256'] != attempt['sha256'] or int(row['size']) != SIZE or
                       row['status'] != 'ok' or row['topic'] != TOPIC or row['qos'] != '0' or row['retain'] != '0')
        delta = (float(row['t_receive']) - float(attempt['t_attempt'])) * 1000
        bad_time += int(delta < 0)
        latencies.append(delta)
        ordered.append(index)
        phase = 'uncut' if cut is None else 'after' if float(attempt['t_attempt']) >= cut else 'before' if float(row['t_receive']) < cut else 'inflight'
        phases[phase]['received'] += 1
    for row in attempts:
        index = int(row['index'])
        phase = 'uncut' if cut is None else 'after' if float(row['t_attempt']) >= cut else 'before'
        phases[phase]['attempts'] += 1
        phases[phase]['missing'] += max(ac[index] - rc[(nonce, index)], 0) if ac[index] == 1 else 0
    events = meta['events']
    checks = {'planned_attempts': len(attempts) == round(meta['rate'] * meta['seconds']) and set(ac) == set(range(len(attempts))),
              'attempt_fixture': all(row['nonce'] == nonce and int(row['size']) == SIZE and
                  row['sha256'] == hashlib.sha256(payload(nonce, int(row['index']))).hexdigest() for row in attempts),
              'no_duplicate_attempts': all(n == 1 for n in ac.values()),
              'queue_returns_complete': ac == qc, 'queue_rc_zero': all(row['rc'] == '0' for row in queued),
              'delivery_complete': missing == 0, 'no_unexpected_or_duplicate': unexpected == 0 and all(n == 1 for n in rc.values()),
              'payload_correct': corrupt == 0, 'nonnegative_latency': bad_time == 0,
              'ordered': all(b > a for a, b in zip(ordered, ordered[1:])),
              'one_socket': sum(event['event'] == 'socket_open' for event in events) == 1,
              'one_connack': [event['rc'] for event in events if event['event'] == 'connack'] == [0],
              'one_subscription': [event['granted'] for event in events if event['event'] == 'suback'] == [[0]],
              'no_unexpected_disconnect': all(event['closing'] for event in events if event['event'] == 'disconnect'),
              'no_client_exception': 'error' not in meta,
              'client_exit_zero': json.loads((run / 'meta.json').read_text())['client_exit'] == 0}
    return {'attempts': len(attempts), 'queue_returns': len(queued), 'received': len(received),
            'missing': missing, 'unexpected': unexpected, 'corrupt': corrupt, 'phases': phases,
            'latency_ms': {name: float(np.quantile(latencies, q)) if latencies else None
                           for name, q in [('median', .5), ('p99', .99), ('max', 1)]}, 'checks': checks}


def public_flow(pcap):
    identities, syns, rst = set(), set(), 0
    with pcap.open('rb') as fh:
        for ts, packet in dpkt.pcap.Reader(fh):
            ip = dpkt.ethernet.Ethernet(packet).data
            if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.tcp.TCP):
                continue
            tcp = ip.data
            if 1883 not in (tcp.sport, tcp.dport):
                continue
            c2s = tcp.dport == 1883
            identity = (socket.inet_ntoa(ip.src if c2s else ip.dst), tcp.sport if c2s else tcp.dport,
                        socket.inet_ntoa(ip.dst if c2s else ip.src), 1883)
            identities.add(identity)
            if c2s and tcp.flags & 2 and not tcp.flags & 16:
                syns.add((identity, tcp.seq))
            rst += int(bool(tcp.flags & 4))
    return {'identities': sorted(identities), 'initial_syns': len(syns), 'rst': rst}


def network(red, control):
    flows = {arm: public_flow(run / 'a1.pcap') for arm, run in [('redirect', red), ('control', control)]}
    if not all(len(flow['identities']) == 1 for flow in flows.values()):
        return {'checks': {'one_flow_each': False}, 'flows': flows, 'reason': 'missing or ambiguous public flow; no longest-flow fallback'}
    row = analyse(red, control)
    done = handover_done(red)
    if done is None:
        return {'primary': row, 'checks': {'handover_present': False}, 'flows': flows}
    r, c = (read_flow(run / 'a1.pcap', 1883) for run in (red, control))
    offset = done - r.t.min()
    c_done = c.t.min() + offset
    wire = wire_pair(red, control, 'mqtt')
    ks = ks_pair(first_ipi(r[r.c2s & (r.len > 0)].t_ticks.to_numpy(), round(done * r.attrs['timestamp_resolution'])),
                 first_ipi(c[c.c2s & (c.len > 0)].t_ticks.to_numpy(), round(c_done * c.attrs['timestamp_resolution'])))
    checks = {'one_flow_each': all(len(flow['identities']) == flow['initial_syns'] == 1 for flow in flows.values()),
              'no_rst': all(flow['rst'] == 0 for flow in flows.values()),
              'migration_ok': json.loads((red / 'migrate.json').read_text().splitlines()[0])['ok'],
              'actual_psh100': row['alert_pkt'] == 100, 'session_continues': row['session_continues'],
              'full20s': bool(row['window_s'] == 20 and r[r.c2s & (r.len > 0)].t.max() >= done + 20 and
                              c[c.c2s & (c.len > 0)].t.max() >= c_done + 20)}
    for arm, run in [('redirect', red), ('control', control)]:
        meta = run / 'mqtt_client.json'
        events = json.loads(meta.read_text())['events'] if meta.exists() else []
        opened = [event for event in events if event['event'] == 'socket_open']
        checks[f'{arm}_role_port_matches'] = len(opened) == 1 and tuple(opened[0]['local'] + opened[0]['peer']) == flows[arm]['identities'][0]
    budgets = {'signed_rtt_le3ms': row['d_rtt_ms'] <= 3, 'abs_rtt_le3ms': abs(row['d_rtt_ms']) <= 3,
               'abs_th_le2pct': abs(row['d_th_pct']) <= 2, 'legacy_retrans_lt0_2pct': row['retrans_pct'] < .2,
               'overlap_lt0_2pct': wire['retrans_redirect']['pct'] < .2}
    return {'primary': row, 'wire': wire, 'flows': flows, 'checks': checks, 'budgets': budgets,
            'ks_descriptive': ks, 'empirical_p': None}
