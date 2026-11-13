"""Persistent SSH fixture; endpoint witness read after every request, not cached across CRIU."""
import json
import os
from pathlib import Path
import sys


def serve(source, incoming, outgoing):
    counter = 0
    for line in incoming:
        index, nonce = line.decode('ascii').split()
        counter += 1
        body = Path(source).read_bytes()
        header = {'id': int(index), 'nonce': nonce, 'counter': counter, 'size': len(body),
                  'endpoint': os.readlink('/proc/self/ns/net'), 'pid': os.getpid()}
        outgoing.write(json.dumps(header).encode('ascii') + b'\n' + body)
        outgoing.flush()


if __name__ == '__main__':
    serve(sys.argv[1], sys.stdin.buffer, sys.stdout.buffer)
