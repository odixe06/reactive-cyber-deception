"""File reads with request IDs, nonce and server counter over one SSH-in-TLS session."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import selectors
import subprocess
import time
import uuid


def run_session(child, seconds, out):
    nonce = uuid.uuid4().hex
    pending, buffer, header, next_id = {}, bytearray(), None, 1
    end, deadline = time.monotonic() + seconds, time.monotonic() + seconds + 10
    reason = 'deadline'
    with open(out, 'w', newline='') as fh, Path(out).with_suffix('.requests.csv').open('w', newline='') as attempted, selectors.DefaultSelector() as selector:
        log, requests = csv.writer(fh), csv.writer(attempted)
        log.writerow(['t_request', 't_done', 'stream', 'status', 'size', 'sha256', 'nonce', 'server_counter'])
        requests.writerow(['t_request', 'stream', 'nonce'])
        selector.register(child.stdout, selectors.EVENT_READ)

        def request():
            nonlocal next_id
            index, next_id = next_id, next_id + 1
            pending[index] = time.time()
            requests.writerow([pending[index], index, nonce])
            attempted.flush()
            child.stdin.write(f'{index} {nonce}\n'.encode('ascii'))
            child.stdin.flush()

        def finish(index, status, body=b'', returned_nonce='', counter=''):
            started = pending.pop(index, time.time())
            log.writerow([started, time.time(), index, status, len(body), hashlib.sha256(body).hexdigest(), returned_nonce, counter])
            fh.flush()

        try:
            for _ in range(4):
                request()
            while pending and time.monotonic() < deadline:
                if not selector.select(timeout=.25):
                    continue
                data = os.read(child.stdout.fileno(), 65536)
                if not data:
                    reason = 'closed'
                    break
                buffer.extend(data)
                while True:
                    if header is None:
                        split = buffer.find(b'\n')
                        if split < 0:
                            break
                        index, returned_nonce, counter, size = bytes(buffer[:split]).decode('ascii').split()
                        header = int(index), returned_nonce, int(counter), int(size)
                        del buffer[:split + 1]
                    index, returned_nonce, counter, size = header
                    if size < 0:
                        raise ValueError('Negative response size')
                    if len(buffer) < size:
                        break
                    body = bytes(buffer[:size])
                    del buffer[:size]
                    status = 'unexpected_id' if index not in pending else 'wrong_nonce' if returned_nonce != nonce else (
                        'wrong_counter' if counter != index else 'ok')
                    finish(index, status, body, returned_nonce, counter)
                    header = None
                    if time.monotonic() < end:
                        request()
        except (OSError, ValueError) as exc:
            reason = type(exc).__name__
            raise
        finally:
            for index in list(pending):
                partial = bytes(buffer) if header is not None and header[0] == index else b''
                finish(index, reason, partial)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--key', required=True)
    parser.add_argument('--file', required=True)
    parser.add_argument('--seconds', type=float, required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    command = ['ssh', '-T', '-p', '2222', '-i', args.key, '-o', 'BatchMode=yes',
               '-o', 'StrictHostKeyChecking=no', '-o', 'UserKnownHostsFile=/dev/null',
               '-o', 'ServerAliveInterval=5', '-o', 'ControlMaster=no', 'corp@127.0.0.1',
               'python3', '/work/experiments/exp1_spe/ssh_content_service.py', '--file', args.file]
    with Path(args.out).with_suffix('.ssh.log').open('wb') as error_log:
        child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=error_log, bufsize=0)
        try:
            run_session(child, args.seconds, args.out)
            child.stdin.close()
            code = child.wait(timeout=5)
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
            child.stdout.close()
            if not child.stdin.closed:
                child.stdin.close()
        raise SystemExit(code)


if __name__ == '__main__':
    main()
