"""Real Paho/socket peer tests plus independent ledger tampering and campaign contract."""
import csv
import json
from pathlib import Path
import socket
import threading

import dpkt
import pytest

from experiments.exp1_spe import mqtt_witness_client as client
from experiments.exp1_spe.mqtt_witness_analysis import application, public_flow, network
from experiments.exp1_spe.mqtt_witness_campaign import command_for, make_plan, PROTOCOL


def packet(sock):
    def exact(n):
        data = b''
        while len(data) < n:
            part = sock.recv(n - len(data))
            if not part:
                raise EOFError
            data += part
        return data
    kind = exact(1)[0]
    size, multiplier = 0, 1
    while True:
        byte = exact(1)[0]
        size += (byte & 127) * multiplier
        if byte < 128:
            break
        multiplier *= 128
    return kind, exact(size)


def encoded(kind, body):
    remaining, length = len(body), bytearray()
    while True:
        digit = remaining % 128
        remaining //= 128
        length.append(digit | (128 if remaining else 0))
        if not remaining:
            return bytes([kind]) + length + body


def exercise(tmp_path, mode='normal'):
    server = socket.socket()
    server.bind(('127.0.0.1', 0))
    server.listen(1)
    server.settimeout(3)
    errors, seen = [], []

    def broker():
        try:
            with server, server.accept()[0] as sock:
                sock.settimeout(3)
                assert packet(sock)[0] == 0x10
                sock.sendall(b'\x20\x02\x00\x00')
                kind, body = packet(sock)
                assert kind == 0x82
                sock.sendall(b'\x90\x03' + body[:2] + b'\x00')
                held = None
                while True:
                    kind, body = packet(sock)
                    if kind == 0xe0:
                        break
                    assert kind == 0x30
                    n = len(seen)
                    seen.append(body)
                    if mode == 'disconnect':
                        break
                    if mode == 'drop' and n == 1:
                        continue
                    if mode == 'corrupt' and n == 1:
                        body = body[:-1] + bytes([body[-1] ^ 1])
                    msg = encoded(0x30, body)
                    if mode == 'reorder' and n == 0:
                        held = msg
                        continue
                    sock.sendall(msg[:7])
                    sock.sendall(msg[7:])
                    if held:
                        sock.sendall(held)
                        held = None
                    if mode == 'duplicate' and n == 1:
                        sock.sendall(msg)
        except Exception as exc:
            errors.append(exc)

    thread = threading.Thread(target=broker, daemon=True)
    thread.start()
    exit_code = client.run('127.0.0.1', server.getsockname()[1], .1, 30, tmp_path, drain=.2)
    thread.join(3)
    assert not thread.is_alive() and not errors
    (tmp_path / 'meta.json').write_text(json.dumps({'client_exit': exit_code}))
    (tmp_path / 'controller').mkdir()
    (tmp_path / 'controller/events.csv').write_text('t,event,detail\n')
    return application(tmp_path), seen


def test_complete_delivery_through_real_paho_fragmented_peer(tmp_path):
    report, seen = exercise(tmp_path)
    assert len(seen) == report['attempts'] == report['received'] == 3
    assert all(report['checks'].values())
    assert report['missing'] == report['unexpected'] == report['corrupt'] == 0


@pytest.mark.parametrize('mode,failed', [('drop', 'delivery_complete'), ('duplicate', 'no_unexpected_or_duplicate'),
                                        ('corrupt', 'payload_correct'), ('reorder', 'ordered')])
def test_receiver_catches_failures_despite_queue_success(tmp_path, mode, failed):
    report, _ = exercise(tmp_path, mode)
    assert report['checks']['queue_rc_zero']
    assert not report['checks'][failed]


def test_analyzer_checks_hash_even_if_success_label_tampered(tmp_path):
    exercise(tmp_path)
    path = tmp_path / 'mqtt.received.csv'
    with path.open() as fh:
        reader = csv.DictReader(fh)
        names, rows = reader.fieldnames, list(reader)
    rows[0]['sha256'] = '0' * 64
    with path.open('w') as fh:
        writer = csv.DictWriter(fh, fieldnames=names)
        writer.writeheader()
        writer.writerows(rows)
    assert application(tmp_path)['corrupt'] == 1


@pytest.mark.parametrize('kind', ['nonce', 'index'])
def test_unknown_receiver_identity_is_missing_and_unexpected(tmp_path, kind):
    exercise(tmp_path)
    path = tmp_path / 'mqtt.received.csv'
    with path.open() as fh:
        reader = csv.DictReader(fh)
        names, rows = reader.fieldnames, list(reader)
    rows[0][kind] = 'f' * 32 if kind == 'nonce' else '99'
    with path.open('w') as fh:
        writer = csv.DictWriter(fh, fieldnames=names)
        writer.writeheader()
        writer.writerows(rows)
    report = application(tmp_path)
    assert report['missing'] == report['unexpected'] == 1


def test_same_client_all_branches_and_frozen_scale(tmp_path):
    for phase, count in [('preflight', 2), ('pilot', 8)]:
        plan = make_plan(phase)
        assert len(plan) == count == PROTOCOL[phase]['runs'] and len(set(plan)) == count
        assert plan == make_plan(phase)
        for rep, branch, arm in plan:
            cmd = command_for(tmp_path, rep, branch, arm)
            assert cmd[cmd.index('--seconds') + 1] == '60'
            assert '--duplex-rate' in cmd and '--mqtt-criu-compat' in cmd and '--honey-blob' not in cmd
            assert cmd[cmd.index('--protos') + 1] == 'mqtt'


def test_payload_integrity_and_short_frame():
    data = client.payload('12' * 16, 5)
    assert len(data) == 1000 and client.decode(data) == ('12' * 16, 5, 'ok')
    assert client.decode(data[:-1])[2] == 'wrong_size'
    assert client.decode(data[:-1] + bytes([data[-1] ^ 1]))[2] == 'corrupt'


def test_disconnect_preserved_even_when_client_returns_zero(tmp_path):
    report, _ = exercise(tmp_path, 'disconnect')
    assert report['checks']['client_exit_zero']
    assert not report['checks']['no_unexpected_disconnect']
    assert report['missing'] > 0


def test_multiple_flow_capture_refuses_longest_flow_selection(tmp_path):
    run = tmp_path / 'run'
    run.mkdir()
    with (run / 'a1.pcap').open('wb') as fh:
        writer = dpkt.pcap.Writer(fh)
        for i, port in enumerate((10001, 10002)):
            tcp = dpkt.tcp.TCP(sport=port, dport=1883, seq=10, flags=2)
            ip = dpkt.ip.IP(src=socket.inet_aton('10.0.0.3'), dst=socket.inet_aton('10.0.0.1'),
                            p=6, data=tcp)
            ip.len = len(ip)
            writer.writepkt(bytes(dpkt.ethernet.Ethernet(type=0x800, data=ip)), ts=1 + i)
    assert len(public_flow(run / 'a1.pcap')['identities']) == 2
    report = network(run, run)
    assert report['checks']['one_flow_each'] is False and 'primary' not in report
