"""One SSH-in-TLS socket per role, fixed source port, complete attempt/terminal ledgers."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import selectors
import subprocess
import time
import uuid


def run_session(child, seconds, out, release=None):
    nonce, pending, buffer, header = uuid.uuid4().hex, {}, bytearray(), None
    next_id, ready = 1, False
    end = time.monotonic() + seconds
    deadline, reason = end + 10, 'deadline'
    with out.open('w', newline='') as fh, out.with_suffix('.requests.csv').open('w', newline='') as attempted, selectors.DefaultSelector() as selector:
        log, requests = csv.writer(fh), csv.writer(attempted)
        log.writerow(['t_request', 't_done', 'stream', 'status', 'size', 'sha256', 'nonce', 'server_counter', 'endpoint', 'pid'])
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

        def finish(index, status, body=b'', response=None):
            response = response or {}
            log.writerow([pending.pop(index, time.time()), time.time(), index, status, len(body),
                          hashlib.sha256(body).hexdigest(), response.get('nonce', ''), response.get('counter', ''),
                          response.get('endpoint', ''), response.get('pid', '')])
            fh.flush()

        try:
            request()  # receipt barrier prevents trigger traffic before both old sessions exist
            while time.monotonic() < deadline:
                if release is None or release.exists():
                    if not pending and time.monotonic() >= end:
                        break
                    if time.monotonic() < end:
                        while len(pending) < 4:
                            request()
                if not selector.select(timeout=.1):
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
                        header = json.loads(bytes(buffer[:split]))
                        del buffer[:split + 1]
                    index, size = int(header['id']), int(header['size'])
                    if size < 0 or size > 262144:
                        raise ValueError('Invalid response size')
                    if len(buffer) < size:
                        break
                    body = bytes(buffer[:size])
                    del buffer[:size]
                    status = ('unexpected_id' if index not in pending else 'wrong_nonce' if header['nonce'] != nonce
                              else 'wrong_counter' if header['counter'] != index else 'ok')
                    finish(index, status, body, header)
                    if not ready and status == 'ok':
                        out.with_suffix('.ready.json').write_text(json.dumps({'t': time.time(), 'nonce': nonce, **header}))
                        ready = True
                    header = None
                    if (release is None or release.exists()) and time.monotonic() < end:
                        request()
        except (OSError, ValueError, KeyError) as exc:
            reason = type(exc).__name__
            raise
        finally:
            for index in list(pending):
                finish(index, reason, bytes(buffer) if header and header.get('id') == index else b'', header)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-ip', required=True)
    parser.add_argument('--source-port', type=int, required=True)
    parser.add_argument('--key', required=True)
    parser.add_argument('--file', required=True)
    parser.add_argument('--seconds', type=float, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--release', type=Path)
    args = parser.parse_args()
    proxy = f'openssl s_client -quiet -connect 10.0.0.1:4433 -bind {args.source_ip}:{args.source_port}'
    command = ['ssh', '-T', '-p', '4433', '-i', args.key, '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',
               '-o', 'StrictHostKeyChecking=no', '-o', 'UserKnownHostsFile=/dev/null', '-o', 'ServerAliveInterval=5',
               '-o', 'ControlMaster=no', '-o', f'ProxyCommand={proxy}', 'corp@10.0.0.1',
               'python3', '/work/experiments/exp1_spe/a_isolation_service.py', args.file]
    with args.out.with_suffix('.ssh.log').open('wb') as error_log:
        child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=error_log, bufsize=0)
        try:
            run_session(child, args.seconds, args.out, args.release)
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
