import csv
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time

import dpkt
import pytest

from experiments.exp1_spe.a_isolation_analysis import PROTOCOL, application, public_flow
from experiments.exp1_spe.a_isolation_campaign import make_plan
from experiments.exp1_spe.a_isolation_client import run_session
from experiments.exp1_spe.a_isolation_service import serve


def test_service_reads_live_endpoint_and_preserves_counter(tmp_path):
    source = tmp_path / 'blob'
    source.write_bytes(b'first')
    outgoing = io.BytesIO()
    serve(source, io.BytesIO(b'1 nonce\n2 nonce\n'), outgoing)
    outgoing.seek(0)
    first = json.loads(outgoing.readline())
    assert outgoing.read(first['size']) == b'first'
    second = json.loads(outgoing.readline())
    assert first['endpoint'] == second['endpoint'] == os.readlink('/proc/self/ns/net')
    assert first['pid'] == second['pid'] == os.getpid()
    assert (first['counter'], second['counter']) == (1, 2)


def test_real_peer_client_receipt_barrier_then_depth4(tmp_path):
    source = tmp_path / 'blob'
    source.write_bytes(b'x' * 262144)
    child = subprocess.Popen([sys.executable, '-m', 'experiments.exp1_spe.a_isolation_service', str(source)],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
    out, release = tmp_path / 'old.csv', tmp_path / 'release'
    errors = []

    def run():
        try:
            run_session(child, .5, out, release)
        except BaseException as exc:
            errors.append(exc)

    worker = threading.Thread(target=run)
    worker.start()
    try:
        deadline = time.monotonic() + 3
        while not out.with_suffix('.ready.json').exists() and time.monotonic() < deadline:
            time.sleep(.01)
        assert out.with_suffix('.ready.json').exists()
        with out.with_suffix('.requests.csv').open() as fh:
            assert len(list(csv.DictReader(fh))) == 1
        release.touch()
        worker.join(timeout=4)
        assert not worker.is_alive() and not errors
        with out.open() as fh:
            terminal = list(csv.DictReader(fh))
        with out.with_suffix('.requests.csv').open() as fh:
            requested = list(csv.DictReader(fh))
        assert len(requested) == len(terminal) > 4
        assert all(row['status'] == 'ok' and row['size'] == '262144' for row in terminal)
        assert [int(row['server_counter']) for row in terminal] == list(range(1, len(terminal) + 1))
    finally:
        child.terminate()
        child.wait(timeout=3)
        worker.join(timeout=2)


def test_eof_keeps_pending_attempt(tmp_path):
    child = subprocess.Popen([sys.executable, '-c', 'import sys;sys.stdin.buffer.readline()'],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
    try:
        run_session(child, .1, tmp_path / 'failed.csv', tmp_path / 'release')
        with (tmp_path / 'failed.csv').open() as fh:
            terminal = list(csv.DictReader(fh))
        assert len(terminal) == 1 and terminal[0]['status'] == 'closed'
        assert not (tmp_path / 'failed.ready.json').exists()
    finally:
        child.wait(timeout=3)


def packet(src, sport, dst, dport, seq, flags):
    tcp = dpkt.tcp.TCP(sport=sport, dport=dport, seq=seq, flags=flags, off=5)
    ip = dpkt.ip.IP(src=socket.inet_aton(src), dst=socket.inet_aton(dst), p=6, data=tcp)
    ip.len = len(ip)
    return bytes(dpkt.ethernet.Ethernet(src=b'\1' * 6, dst=b'\2' * 6, type=0x800, data=ip))


def test_public_flow_uses_exact_identity_instead_of_longest(tmp_path):
    path = tmp_path / 'mixed.pcap'
    with path.open('wb') as fh:
        writer = dpkt.pcap.Writer(fh)
        writer.writepkt(packet('10.0.0.3', 43001, '10.0.0.1', 4433, 12, 2), ts=1)
        writer.writepkt(packet('10.0.0.3', 43003, '10.0.0.1', 4433, 24, 2), ts=2)
        writer.writepkt(packet('10.0.0.1', 4433, '10.0.0.3', 43003, 30, 16), ts=99)
    frame, witness = public_flow(path, '10.0.0.3', 43001)
    assert len(frame) == 1 and witness['first_syn'] == 1
    assert witness['distinct_client_syns'] == 1
    assert public_flow(path, '10.0.0.5', 43001)[0].empty


def test_preflight_and_pilot_are_separate_and_control_has_cut_reference():
    assert len(make_plan('preflight')) == PROTOCOL['preflight']['runs'] == 4
    assert len(make_plan('pilot')) == PROTOCOL['pilot']['runs'] == 8
    for phase in ('preflight', 'pilot'):
        plan = make_plan(phase)
        for index in range(0, len(plan), 2):
            assert plan[index][:2] == plan[index + 1][:2]
            assert (plan[index][2], plan[index + 1][2]) == ('redirect', 'control')


def fixture_application(root, monkeypatch, branch='f_a'):
    from experiments.exp1_spe import a_isolation_analysis as analysis
    import hashlib
    endpoints = {name: {'netns': name} for name in ('h1', 'h2', 'vlegit', 'hlegit')}
    meta = {'branch': branch, 'control_offset': None, 'client_exit': {role: 0 for role in PROTOCOL['roles']},
            'real_sha256': hashlib.sha256(b'x').hexdigest()}
    for name, value in [('meta.json', meta), ('endpoints.json', endpoints), ('workload_start.json', {'t': 1}),
                        ('cut.json', {'t': 10}), ('release.json', {'t': 3}), ('new_gate.json', {'t': 11})]:
        (root / name).write_text(json.dumps(value))
    relay = []
    for role, port in PROTOCOL['roles'].items():
        attack, old = role.startswith('attacker'), role.endswith('_old')
        victim = 'h1' if attack else 'vlegit'
        expected = 'h2' if attack else 'hlegit' if branch == 'f_noa' else 'vlegit'
        ip = '10.0.0.3' if attack else '10.0.0.5'
        relay.append({'public_peer': [ip, port], 'private_peer': ['172.16.0.1' if attack else '172.16.0.2', 4433],
                      'private_local': ['172.16.0.3', port], 'expected': expected})
        samples = [(1, 2, victim), (2, 12, expected)] if old else [(1, 12, expected)]
        with (root / f'{role}.requests.csv').open('w') as fh, (root / f'{role}.csv').open('w') as output:
            requests = csv.DictWriter(fh, fieldnames=['t_request', 'stream', 'nonce'])
            terminal = csv.DictWriter(output, fieldnames=['t_request', 't_done', 'stream', 'status', 'size', 'sha256', 'nonce', 'server_counter', 'endpoint', 'pid'])
            requests.writeheader(); terminal.writeheader()
            for index, done, endpoint in samples:
                request = {'t_request': done, 'stream': index, 'nonce': role}
                requests.writerow(request)
                terminal.writerow({**request, 't_done': done, 'status': 'ok', 'size': 262144, 'sha256': meta['real_sha256'],
                                   'server_counter': index, 'endpoint': endpoint, 'pid': 200 + port})
        (root / f'{role}.ready.json').write_text(json.dumps({'t': 2 if old else 12}))
    (root / 'relay.jsonl').write_text('\n'.join(json.dumps(value) for value in relay))
    (root / 'migrate.json').write_text(json.dumps({'ok': True}) + '\n')
    monkeypatch.setattr(analysis, 'trigger', lambda run: {'t': 4, 'ordinal': 100})
    monkeypatch.setattr(analysis, 'public_flow', lambda path, ip, port: (None, {'distinct_client_syns': 1, 'rst': 0, 'first_syn': 1 if port in (43001, 43002) else 11}))
    monkeypatch.setattr(analysis, 'private_payload', lambda path, connection, after: 100 if path.stem == connection['expected'] else 0)


def test_endpoint_isolation_and_noa_positive_control(tmp_path, monkeypatch):
    fixture_application(tmp_path, monkeypatch)
    assert application(tmp_path)['isolation_pass']
    fixture_application(tmp_path, monkeypatch, 'f_noa')
    result = application(tmp_path)
    assert result['expected_branch_behavior'] and not result['isolation_pass']
    assert result['roles']['legit_old']['legit_diverted'] == 1


@pytest.mark.parametrize('failure', ['missing', 'duplicate', 'counter', 'nonce', 'endpoint', 'size'])
def test_application_rejects_incomplete_or_corrupt_state(tmp_path, monkeypatch, failure):
    fixture_application(tmp_path, monkeypatch)
    path = tmp_path / 'legit_old.csv'
    with path.open() as fh:
        reader = csv.DictReader(fh)
        fields, records = reader.fieldnames, list(reader)
    if failure == 'missing':
        records.pop()
    elif failure == 'duplicate':
        records.append(records[-1])
    else:
        field = {'counter': 'server_counter', 'nonce': 'nonce', 'endpoint': 'endpoint', 'size': 'size'}[failure]
        records[-1][field] = '0' if failure == 'size' else 'wrong'
    with path.open('w') as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader(); writer.writerows(records)
    assert not application(tmp_path)['isolation_pass']


def test_relay_records_backend_reset_after_client_eof_with_identity():
    """stunnel-like backend: on client TCP EOF without TLS close_notify, reset (SO_LINGER 0)."""
    import struct
    from experiments.exp1_spe.a_isolation_relay import relay
    listener = socket.create_server(('127.0.0.1', 0))
    rows = []
    client_side = socket.create_connection(listener.getsockname())
    public, _ = listener.accept()
    backend_listener = socket.create_server(('127.0.0.1', 0))
    backend = socket.create_connection(backend_listener.getsockname())
    server, _ = backend_listener.accept()

    def stunnel_like():
        assert server.recv(10) == b'ping'
        server.sendall(b'pong')
        assert server.recv(10) == b''
        server.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))
        server.close()
    worker = threading.Thread(target=stunnel_like)
    worker.start()
    thread = threading.Thread(target=relay, args=(public, backend, rows.append))
    thread.start()
    client_side.sendall(b'ping')
    assert client_side.recv(10) == b'pong'
    client_side.shutdown(socket.SHUT_WR)
    thread.join(timeout=3)
    worker.join(timeout=3)
    client_side.close(); listener.close(); backend_listener.close()
    errors = [row for row in rows if 'error' in row]
    assert not thread.is_alive() and len(errors) == 1
    error = errors[0]
    assert error['socket'] == 'backend' and error['op'] == 'recv' and 'ConnectionResetError' in error['error']
    assert error['public_peer'] is not None
    assert error['client_eof_t'] is not None and error['t'] >= error['client_eof_t']


@pytest.mark.parametrize('case,passes', [('teardown', True), ('before_done', False), ('no_identity', False),
                                         ('no_client_eof', False)])
def test_relay_gate_allows_only_identified_teardown_errors(tmp_path, monkeypatch, case, passes):
    fixture_application(tmp_path, monkeypatch)
    relay = [json.loads(line) for line in (tmp_path / 'relay.jsonl').read_text().splitlines()]
    error = {'t': 13, 'error': 'ConnectionResetError(104)', 'public_peer': ['10.0.0.5', 43002], 'socket': 'backend',
             'op': 'recv', 'client_eof_t': 12.5, 'backend_eof_t': None}
    if case == 'before_done':
        error.update(t=11, client_eof_t=11)
    elif case == 'no_identity':
        error = {'t': 13, 'error': 'ConnectionResetError(104)'}
    elif case == 'no_client_eof':
        error['client_eof_t'] = None
    relay += [{'t': 12.5, 'public_peer': ['10.0.0.5', 43002], 'eof': 'client'}, error]
    (tmp_path / 'relay.jsonl').write_text('\n'.join(json.dumps(value) for value in relay))
    result = application(tmp_path)
    assert result['isolation_pass'] is passes
    assert result['roles']['legit_old']['relay_teardown_errors'] == (1 if passes else 0)


@pytest.mark.parametrize('honey_bytes_at_honey,passes', [(True, True), (False, False)])
def test_d_requires_honey_body_from_honey_endpoint_and_real_from_victim(tmp_path, monkeypatch, honey_bytes_at_honey, passes):
    fixture_application(tmp_path, monkeypatch)
    meta = json.loads((tmp_path / 'meta.json').read_text())
    meta['honey_sha256'] = 'honey-hash'
    (tmp_path / 'meta.json').write_text(json.dumps(meta))
    for role in PROTOCOL['roles']:
        path = tmp_path / f'{role}.csv'
        with path.open() as fh:
            reader = csv.DictReader(fh)
            fields, records = reader.fieldnames, list(reader)
        for record in records:
            if record['endpoint'] in ('h2', 'hlegit') and honey_bytes_at_honey:
                record['sha256'] = 'honey-hash'
        with path.open('w') as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader(); writer.writerows(records)
    result = application(tmp_path)
    assert result['isolation_pass'] is passes
    assert result['roles']['attacker_old']['honey_body_after'] == (1 if passes else 0)
    assert result['roles']['legit_old']['honey_body_after'] == 0


def test_teardown_rst_after_client_fin_is_separate_from_session_rst(tmp_path):
    path = tmp_path / 'teardown.pcap'
    with path.open('wb') as fh:
        writer = dpkt.pcap.Writer(fh)
        writer.writepkt(packet('10.0.0.5', 43002, '10.0.0.1', 4433, 1, dpkt.tcp.TH_SYN), ts=1)
        writer.writepkt(packet('10.0.0.5', 43002, '10.0.0.1', 4433, 2, dpkt.tcp.TH_FIN | dpkt.tcp.TH_ACK), ts=5)
        writer.writepkt(packet('10.0.0.5', 43002, '10.0.0.1', 4433, 3, dpkt.tcp.TH_RST), ts=6)
    witness = public_flow(path, '10.0.0.5', 43002)[1]
    assert witness['rst'] == 1 and witness['rst_before_client_fin'] == 0 and witness['client_fin'] == 5
    with path.open('wb') as fh:
        writer = dpkt.pcap.Writer(fh)
        writer.writepkt(packet('10.0.0.5', 43002, '10.0.0.1', 4433, 1, dpkt.tcp.TH_SYN), ts=1)
        writer.writepkt(packet('10.0.0.1', 4433, '10.0.0.5', 43002, 9, dpkt.tcp.TH_RST), ts=3)
    assert public_flow(path, '10.0.0.5', 43002)[1]['rst_before_client_fin'] == 1
