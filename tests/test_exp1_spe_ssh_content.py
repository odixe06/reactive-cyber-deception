import csv
from hashlib import sha256
import io
from pathlib import Path
import subprocess
import sys

import pytest

from experiments.exp1_spe.ssh_content_client import run_session
from experiments.exp1_spe.ssh_content_service import serve


SERVICE = Path(__file__).resolve().parents[1] / 'experiments/exp1_spe/ssh_content_service.py'


def test_service_reopens_file_and_keeps_counter_in_process(tmp_path):
    blob = tmp_path / 'blob'
    blob.write_bytes(b'real')
    class Requests:
        def __iter__(self):
            yield b'1 token\n'
            blob.write_bytes(b'honey')
            yield b'2 token\n'
    output = io.BytesIO()
    serve(blob, Requests(), output)
    assert output.getvalue() == b'1 token 1 4\nreal2 token 2 5\nhoney'


def test_client_ledger_and_server_counter_over_real_process_pipes(tmp_path):
    blob = tmp_path / 'blob'
    blob.write_bytes(b'payload\nwith binary\0')
    child = subprocess.Popen([sys.executable, '-B', str(SERVICE), '--file', str(blob)],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
    output = tmp_path / 'content.csv'
    try:
        run_session(child, 0, output)
        child.stdin.close()
        assert child.wait(timeout=5) == 0
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()
        child.stdout.close()
    with output.open() as fh:
        rows = list(csv.DictReader(fh))
    with output.with_suffix('.requests.csv').open() as fh:
        requests = list(csv.DictReader(fh))
    assert len(rows) == len(requests) == 4
    assert [row['server_counter'] for row in rows] == ['1', '2', '3', '4']
    assert all(row['status'] == 'ok' and row['sha256'] == sha256(blob.read_bytes()).hexdigest() for row in rows)
    assert {row['nonce'] for row in rows} == {row['nonce'] for row in requests}


@pytest.mark.parametrize('fault', ['eof', 'partial', 'wrong_nonce', 'wrong_counter'])
def test_failed_ssh_channel_keeps_all_queued_requests(tmp_path, fault):
    program = """import sys
line = sys.stdin.buffer.readline().decode().split()
for _ in range(3):
    sys.stdin.buffer.readline()
index, nonce = line
fault = sys.argv[1]
if fault != 'eof':
    nonce = 'bad' if fault == 'wrong_nonce' else nonce
    counter = 99 if fault == 'wrong_counter' else 1
    sys.stdout.buffer.write(f'{index} {nonce} {counter} 4\\n'.encode())
    sys.stdout.buffer.write(b'ab' if fault == 'partial' else b'abcd')
    sys.stdout.buffer.flush()
"""
    child = subprocess.Popen([sys.executable, '-c', program, fault], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, bufsize=0)
    output = tmp_path / 'content.csv'
    try:
        run_session(child, 0, output)
        child.stdin.close()
        child.wait(timeout=5)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()
        child.stdout.close()
    with output.open() as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 4 and {row['stream'] for row in rows} == {'1', '2', '3', '4'}
    assert all(row['status'] != 'ok' for row in rows)
    if fault == 'partial':
        first = next(row for row in rows if row['stream'] == '1')
        assert first['size'] == '2' and first['sha256'] == sha256(b'ab').hexdigest()
