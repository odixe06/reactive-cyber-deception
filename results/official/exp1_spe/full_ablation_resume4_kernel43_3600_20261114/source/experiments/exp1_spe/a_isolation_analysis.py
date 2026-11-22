"""A ledgers and endpoint proof, with explicit public/private flow identities."""
from collections import Counter
import csv
import json
from pathlib import Path
import socket

import dpkt
import pandas as pd

from experiments.exp1_spe.ks import first_ipi, ks_pair
from experiments.exp1_spe.ssh_content_analysis import window_stats
from experiments.exp1_spe.wire import retransmits

PROTOCOL = json.loads(Path(__file__).with_name('a_isolation_protocol.json').read_text())


def rows(path):
    if not path.is_file():
        return []
    with path.open() as fh:
        return list(csv.DictReader(fh))


def public_flow(path, ip_text, source_port):
    packets, identities, syns = [], set(), set()
    with path.open('rb') as fh:
        magic = fh.read(4)
        fh.seek(0)
        resolution = 10**9 if magic in (b'\x4d\x3c\xb2\xa1', b'\xa1\xb2\x3c\x4d') else 10**6
        for timestamp, raw in dpkt.pcap.Reader(fh):
            ip = dpkt.ethernet.Ethernet(raw).data
            if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.tcp.TCP):
                continue
            tcp, src, dst = ip.data, socket.inet_ntoa(ip.src), socket.inet_ntoa(ip.dst)
            c2s = (src, tcp.sport, dst, tcp.dport) == (ip_text, source_port, '10.0.0.1', 4433)
            s2c = (dst, tcp.dport, src, tcp.sport) == (ip_text, source_port, '10.0.0.1', 4433)
            if not (c2s or s2c):
                continue
            identities.add((ip_text, source_port, '10.0.0.1', 4433))
            if c2s and tcp.flags & dpkt.tcp.TH_SYN and not tcp.flags & dpkt.tcp.TH_ACK:
                syns.add(tcp.seq)
            tsval = tsecr = None
            for kind, value in dpkt.tcp.parse_opts(tcp.opts):
                if kind == dpkt.tcp.TCP_OPT_TIMESTAMP and len(value) == 8:
                    tsval, tsecr = int.from_bytes(value[:4], 'big'), int.from_bytes(value[4:], 'big')
            packets.append((float(timestamp), c2s, source_port, tcp.seq, ip.len - ip.hl * 4 - tcp.off * 4,
                            int(tcp.flags), tsval, tsecr, round(timestamp * resolution)))
    frame = pd.DataFrame(packets, columns=['t', 'c2s', 'cport', 'seq', 'len', 'flags', 'tsval', 'tsecr', 't_ticks'])
    frame.attrs['timestamp_resolution'] = resolution
    client_fin = next((p[0] for p in packets if p[1] and p[5] & dpkt.tcp.TH_FIN), None)
    rst = [p[0] for p in packets if p[5] & 4]
    return frame, {'identity': sorted(identities), 'distinct_client_syns': len(syns),
                   'first_syn': next((p[0] for p in packets if p[1] and p[5] & 2 and not p[5] & 16), None),
                   'rst': len(rst), 'client_fin': client_fin,
                   'rst_before_client_fin': sum(client_fin is None or t < client_fin for t in rst)}


def private_payload(path, connection, after):
    total = 0
    peer, local = connection['private_peer'], connection['private_local']
    with path.open('rb') as fh:
        for timestamp, raw in dpkt.pcap.Reader(fh):
            ip = dpkt.ethernet.Ethernet(raw).data
            if not isinstance(ip, dpkt.ip.IP) or not isinstance(ip.data, dpkt.tcp.TCP):
                continue
            tcp = ip.data
            if (socket.inet_ntoa(ip.src), tcp.sport, socket.inet_ntoa(ip.dst), tcp.dport) == (*peer, *local) and timestamp >= after:
                total += max(0, ip.len - ip.hl * 4 - tcp.off * 4)
    return total


def trigger(run):
    events = rows(run / 'controller/events.csv')
    alerts = [event for event in events if event['event'] == 'alert']
    if not alerts:
        return {'t': None, 'ordinal': None}
    event = alerts[0]
    detail = json.loads(event['detail'])
    frame, _ = public_flow(run / 'a1.pcap', '10.0.0.3', PROTOCOL['roles']['attacker_old'])
    sent = frame[frame.c2s & (frame.len > 0) & ((frame['flags'] & 0x18) == 0x18)]
    hits = [index + 1 for index, value in enumerate(sent.seq) if value == detail.get('alert_seq')]
    return {'t': float(event['t']), 'ordinal': hits[0] if hits else None}


def expected_body(row, meta, endpoints):
    """D on (honey_sha256 set): a response produced in a honey namespace must carry honey bytes, a victim one real bytes."""
    honey = {endpoints[name]['netns'] for name in ('h2', 'hlegit')}
    return meta['honey_sha256'] if meta.get('honey_sha256') and row['endpoint'] in honey else meta['real_sha256']


def relay_gate(relay, roles):
    """Prospective gate (2026-11-13): relay errors allowed only as teardown, after that role's client EOF and last reply."""
    connections = [value for value in relay if 'private_peer' in value]
    by_peer = {tuple(value['public_peer']): role for role, port in PROTOCOL['roles'].items()
               for value in connections if value['public_peer'][1] == port}
    errors = [value for value in relay if 'error' in value]
    known = [value for value in errors if value.get('public_peer') and tuple(value['public_peer']) in by_peer
             and value.get('socket') in ('client', 'backend') and value.get('op') in ('recv', 'send', 'shutdown')]

    def teardown(value):
        role = by_peer[tuple(value['public_peer'])]
        eof, done = value.get('client_eof_t'), roles[role]['last_done']
        return eof is not None and done is not None and value['t'] >= eof >= done
    for role in roles:
        roles[role]['relay_teardown_errors'] = sum(by_peer.get(tuple(value['public_peer'])) == role for value in known if teardown(value))
    return {'relay_four_connections': len(connections) == 4 and len(by_peer) == 4 and len(relay) == len(connections) + len(errors)
                + sum('eof' in value for value in relay),
            'relay_errors_identified': len(known) == len(errors),
            'relay_no_error_before_teardown': all(teardown(value) for value in known)}


def application(run):
    meta = json.loads((run / 'meta.json').read_text())
    endpoints = json.loads((run / 'endpoints.json').read_text())
    start = json.loads((run / 'workload_start.json').read_text())['t']
    is_control = meta['control_offset'] is not None
    cut = (start + float(meta['control_offset']) if is_control else
           json.loads((run / 'cut.json').read_text())['t'] if (run / 'cut.json').is_file() else None)
    relay = [json.loads(line) for line in (run / 'relay.jsonl').read_text().splitlines()]
    release = json.loads((run / 'release.json').read_text())['t'] if (run / 'release.json').is_file() else None
    gate = json.loads((run / 'new_gate.json').read_text())['t'] if (run / 'new_gate.json').is_file() else None
    alert = trigger(run)
    roles, checks = {}, {}
    for role, port in PROTOCOL['roles'].items():
        ip = PROTOCOL['identity']['attacker' if role.startswith('attacker') else 'legit']
        request, terminal = rows(run / f'{role}.requests.csv'), rows(run / f'{role}.csv')
        counts, returned = Counter(row['stream'] for row in request), Counter(row['stream'] for row in terminal)
        missing, unexpected = sum((counts - returned).values()), sum((returned - counts).values())
        requested = {row['stream']: row for row in request}
        valid = [row for row in terminal if row['status'] == 'ok' and int(row['size']) == PROTOCOL['body_size']
                 and row['sha256'] == expected_body(row, meta, endpoints) and row['stream'] in requested
                 and row['nonce'] == requested[row['stream']]['nonce'] and row['server_counter'] == row['stream']
                 and row['t_request'] == requested[row['stream']]['t_request']]
        victim = 'h1' if role.startswith('attacker') else 'vlegit'
        honey = 'h2' if role.startswith('attacker') else 'hlegit'
        expected = victim if is_control or (role.startswith('legit') and meta['branch'] == 'f_a') else honey
        after = [row for row in valid if cut is not None and float(row['t_request']) >= cut]
        before = [row for row in valid if cut is not None and float(row['t_done']) < cut]
        matches = [value for value in relay if value.get('public_peer') == [ip, port] and 'private_peer' in value]
        frame, wire = public_flow(run / ('a1.pcap' if role.startswith('attacker') else 'l1.pcap'), ip, port)
        backend = {name: private_payload(run / f'{name}.pcap', matches[0], cut) if len(matches) == 1 and cut is not None else None
                   for name in (victim, honey)}
        endpoint_wrong = sum(row['endpoint'] != endpoints[expected]['netns'] for row in after)
        role_checks = {'all_attempts_complete': bool(request) and missing == unexpected == 0 and counts == returned,
                       'no_duplicate_ids': all(n == 1 for n in counts.values()) and all(n == 1 for n in returned.values()),
                       'body_nonce_counter_valid': bool(terminal) and len(valid) == len(terminal),
                       'one_nonce': len({row['nonce'] for row in request}) == 1,
                       'client_exit_zero': meta['client_exit'].get(role) == 0,
                       'one_public_syn_no_rst': wire['distinct_client_syns'] == 1 and wire.get('rst_before_client_fin', wire['rst']) == 0,
                       'one_relay_identity': len(matches) == 1,
                       'postcut_endpoint_correct': bool(after) and endpoint_wrong == 0,
                       'backend_payload_at_expected_endpoint': backend.get(expected) is not None and backend[expected] > 0,
                       'no_payload_at_other_backend': backend.get(honey if expected == victim else victim) == 0}
        if role.endswith('_old'):
            ready_file = run / f'{role}.ready.json'
            ready = json.loads(ready_file.read_text()) if ready_file.is_file() else None
            role_checks.update({'receipt_before_release': ready is not None and release is not None and ready['t'] <= release,
                                'receipt_before_alert': ready is not None and alert['t'] is not None and ready['t'] < alert['t'],
                                'successful_receipt_before_cut': bool(before),
                                'same_server_process': bool(valid) and len({row['pid'] for row in valid}) == 1,
                                'victim_before_cut': bool(before) and all(row['endpoint'] == endpoints[victim]['netns'] for row in before)})
        else:
            role_checks['new_syn_after_gate_and_cut'] = cut is not None and gate is not None and wire['first_syn'] is not None and wire['first_syn'] >= gate >= cut
        checks[role] = role_checks
        roles[role] = {'last_done': max((float(row['t_done']) for row in terminal), default=None),
                       'attempts': len(request), 'terminal': len(terminal), 'missing': missing, 'unexpected': unexpected,
                       'invalid': len(terminal) - len(valid), 'after': len(after), 'wrong_endpoint_after': endpoint_wrong,
                       'expected_endpoint': expected, 'wire': wire, 'backend_payload_after': backend,
                       'honey_body_after': sum(bool(meta.get('honey_sha256')) and row['sha256'] == meta['honey_sha256'] for row in after),
                       'legit_diverted': sum(row['endpoint'] == endpoints[honey]['netns'] for row in after) if role.startswith('legit') else 0}
    migrations = [json.loads(line) for line in (run / 'migrate.json').read_text().splitlines()] if (run / 'migrate.json').is_file() else []
    global_checks = {'cut_or_control_offset': cut is not None, 'old_receipts_released': release is not None,
                     'actual_alert_packet100': alert['ordinal'] == 100,
                     'migration_success_or_control': not migrations if is_control else bool(migrations) and all(value['ok'] for value in migrations),
                     'new_clients_released': gate is not None,
                     **relay_gate(relay, roles)}
    isolation_pass = (all(all(value.values()) for value in checks.values()) and all(global_checks.values()) and
                      all(roles[role]['legit_diverted'] == 0 for role in roles if role.startswith('legit')))
    return {'cut': cut, 'start': start, 'trigger': alert, 'roles': roles, 'checks': checks, 'global_checks': global_checks,
            'expected_branch_behavior': all(all(value.values()) for value in checks.values()) and all(global_checks.values()),
            'isolation_pass': isolation_pass, 'branch': meta['branch'], 'is_control': is_control}


def network(red, control):
    r_app, c_app = application(red), application(control)
    results = {}
    for role, port in PROTOCOL['roles'].items():
        ip = PROTOCOL['identity']['attacker' if role.startswith('attacker') else 'legit']
        pcap = 'a1.pcap' if role.startswith('attacker') else 'l1.pcap'
        r, c = (public_flow(run / pcap, ip, port)[0] for run in (red, control))
        cut, c_cut = r_app['cut'], c_app['cut']
        if cut is None or c_cut is None or r.empty or c.empty:
            results[role] = {'verdict': 'N/A', 'checks': {'scale': False}}
            continue
        a, b = window_stats(r, cut), window_stats(c, c_cut)
        d_rtt, d_th = a['rtt_ms'] - b['rtt_ms'], 100 * (a['th_mbps'] / b['th_mbps'] - 1) if b['th_mbps'] else None
        overlap = retransmits(r, False, cut - .3)
        checks = {'signed_rtt_le3': d_rtt <= 3, 'abs_rtt_le3': abs(d_rtt) <= 3,
                  'abs_th_le2': d_th is not None and abs(d_th) <= 2,
                  'legacy_retrans_lt0_2': a['legacy_retrans_pct'] is not None and a['legacy_retrans_pct'] < .2,
                  'overlap_lt0_2': overlap['pct'] < .2,
                  'full20s_each': all(bool(frame[(~frame.c2s) & (frame.len > 0)].t.max() >= point + 20)
                                       for frame, point in ((r, cut), (c, c_cut)))}
        r_ipi = first_ipi(r[(~r.c2s) & (r.len > 0)].t_ticks.to_numpy(), round(cut * r.attrs['timestamp_resolution']))
        c_ipi = first_ipi(c[(~c.c2s) & (c.len > 0)].t_ticks.to_numpy(), round(c_cut * c.attrs['timestamp_resolution']))
        results[role] = {'redirect': a, 'control': b, 'd_rtt_ms': d_rtt, 'd_th_pct': d_th,
                         'overlap': overlap, 'ks_descriptive': ks_pair(r_ipi, c_ipi), 'empirical_p': None,
                         'checks': {name: bool(value) for name, value in checks.items()}}
    return results
