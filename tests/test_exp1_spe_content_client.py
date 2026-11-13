import csv
import hashlib
import socket

import h2.config
import h2.connection
import h2.events
import pytest

from experiments.exp1_spe.h2_content_client import run_session


class Peer:
    """Real in-memory H2 peer; transport faults do not require a lab or TLS keys."""
    def __init__(self, fault):
        self.server = h2.connection.H2Connection(h2.config.H2Configuration(client_side=False))
        self.server.initiate_connection()
        self.fault, self.requests, self.served = fault, [], False

    def sendall(self, data):
        for event in self.server.receive_data(data):
            if isinstance(event, h2.events.RequestReceived):
                self.requests.append(event.stream_id)

    def recv(self, size):
        if self.served:
            return b''
        self.served = True
        if self.fault == 'partial':
            self.server.send_headers(self.requests[0], [(':status', '200')])
            self.server.send_data(self.requests[0], b'abc', end_stream=False)
        elif self.fault == 'reset':
            self.server.reset_stream(self.requests[0], error_code=8)
        elif self.fault == 'goaway':
            self.server.close_connection(error_code=2)
        elif self.fault == 'broken_pipe':
            raise BrokenPipeError('transport failed')
        elif self.fault == 'eof':
            return b''
        elif self.fault == 'complete':
            for stream in self.requests:
                self.server.send_headers(stream, [(':status', '200')])
                self.server.send_data(stream, b'abc', end_stream=True)
        return self.server.data_to_send()


@pytest.mark.parametrize('fault', ['eof', 'partial', 'reset', 'goaway', 'broken_pipe'])
def test_every_attempt_has_one_terminal_row_even_after_transport_failure(tmp_path, fault):
    peer = Peer(fault)
    output = tmp_path / 'content.csv'
    if fault == 'broken_pipe':
        with pytest.raises(BrokenPipeError):
            run_session(peer, 3, 0.1, output)
    else:
        run_session(peer, 3, 0.1, output)
    with output.with_suffix('.requests.csv').open() as fh:
        attempted = list(csv.DictReader(fh))
    with output.open() as fh:
        completed = list(csv.DictReader(fh))
    assert len(attempted) == len(completed) == 3
    assert {row['stream'] for row in attempted} == {row['stream'] for row in completed} == {'1', '3', '5'}
    assert all(row['status'] != '200' for row in completed)
    starts = {row['stream']: row['t_request'] for row in attempted}
    assert all(row['t_request'] == starts[row['stream']] for row in completed)
    if fault == 'partial':
        row = next(row for row in completed if row['stream'] == '1')
        assert row['size'] == '3' and row['sha256'] == hashlib.sha256(b'abc').hexdigest()
        assert row['status'] == 'closed'


def test_deadline_keeps_pending_requests_as_failures(tmp_path, monkeypatch):
    peer, now = Peer('eof'), [0.0]
    def timed_out(size):
        now[0] += 20
        raise socket.timeout()
    peer.recv = timed_out
    monkeypatch.setattr('experiments.exp1_spe.h2_content_client.time.time', lambda: now[0])
    output = tmp_path / 'content.csv'
    run_session(peer, 2, 1, output)
    with output.open() as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 2 and {row['status'] for row in rows} == {'deadline'}


def test_completed_bodies_keep_status_size_hash_and_request_identity(tmp_path, monkeypatch):
    peer, now = Peer('complete'), [0.0]
    original = peer.recv
    def response(size):
        now[0] = 2.0
        return original(size)
    peer.recv = response
    monkeypatch.setattr('experiments.exp1_spe.h2_content_client.time.time', lambda: now[0])
    output = tmp_path / 'content.csv'
    run_session(peer, 2, 1, output)
    with output.open() as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 2 and {row['stream'] for row in rows} == {'1', '3'}
    assert all(row['status'] == '200' and row['size'] == '3' and
               row['sha256'] == hashlib.sha256(b'abc').hexdigest() for row in rows)
